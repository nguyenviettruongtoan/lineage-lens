mod json;
mod lcs;
mod model;
use lcs::{alternatives, analyze, best_path, compose, count_paths};
use model::{read, self_origins, Origins, Revision};
use std::fs;
use std::io::{self, Write};

const HELP: &str = "Usage: lineage-lens analyze OLD NEW [--html OUTPUT | --json OUTPUT]\n       lineage-lens chain FILE1 FILE2 [FILE3 ...] --html OUTPUT";

fn json_document(revs: &[Revision], origins: &[Origins], maps: &[lcs::Mapping]) -> String {
    let mut output = String::from("{\"revisions\":[");
    for (index, rev) in revs.iter().enumerate() {
        if index > 0 {
            output.push(',');
        }
        output.push_str(&format!(
            "{{\"name\":{},\"lines\":{}}}",
            json::quote(&rev.name),
            rev.lines.len()
        ));
    }
    output.push_str("],\"steps\":[");
    for (index, map) in maps.iter().enumerate() {
        if index > 0 {
            output.push(',');
        }
        let (ambiguous, unmatched, forced) = alternatives(map);
        let changed = revs[index].lines.len() + revs[index + 1].lines.len() - 2 * map.length;
        let path_count = count_paths(map, &revs[index].lines, &revs[index + 1].lines);
        let paths = if path_count == u64::MAX {
            "\"at least 2^64 - 1\"".to_string()
        } else {
            path_count.to_string()
        };
        output.push_str(&format!(
            "{{\"lcs\":{},\"edits\":{},\"ambiguous\":{},\"optionalNew\":{},\"forced\":{},\"paths\":{}}}",
            map.length,changed,ambiguous,unmatched,forced,
            paths));
    }
    output.push_str("],\"lines\":[");
    for (j, line) in revs.last().unwrap().lines.iter().enumerate() {
        if j > 0 {
            output.push(',');
        }
        output.push_str(&format!(
            "{{\"number\":{},\"text\":{},\"newline\":{},\"origins\":[",
            j + 1,
            json::quote(line.display()),
            line.ends_with_newline
        ));
        for (k, (rev, row)) in origins[j].iter().enumerate() {
            if k > 0 {
                output.push(',');
            }
            output.push_str(&format!("[{},{}]", rev, row));
        }
        output.push_str("]}");
    }
    output.push_str("]}");
    output
}

fn html_document(data: &str) -> String {
    // Escape the closing script tag within JSON before interpolating.
    let template = include_str!("viewer.html");
    template.replace("/*__PAYLOAD__*/null", data)
}

fn run(args: &[String]) -> Result<(), String> {
    let (mode, flag) = match args.get(1).map(String::as_str) {
        Some("analyze") => (
            "analyze",
            args.iter().position(|a| a == "--html" || a == "--json"),
        ),
        Some("chain") => ("chain", args.iter().position(|a| a == "--html")),
        _ => return Err(HELP.to_string()),
    };
    let split = flag.unwrap_or(args.len());
    if split < 4
        || (mode == "analyze" && split != 4)
        || (mode == "chain" && flag.is_none())
        || (flag.is_some() && split + 2 != args.len())
    {
        return Err(HELP.to_string());
    }
    let mut revs = Vec::new();
    for filename in &args[2..split] {
        revs.push(read(filename)?);
    }
    let mut origins = self_origins(&revs[0], 0);
    let mut maps = Vec::new();
    for (index, pair) in revs.windows(2).enumerate() {
        let map = analyze(&pair[0].lines, &pair[1].lines)?;
        origins = compose(&map, &origins, index + 1);
        maps.push(map);
    }
    let payload = json_document(&revs, &origins, &maps);
    if let Some(flag) = flag {
        let body = if args[flag] == "--json" {
            payload
        } else {
            html_document(&payload)
        };
        fs::write(&args[flag + 1], body).map_err(|e| format!("{}: {e}", args[flag + 1]))?;
    } else {
        let map = &maps[0];
        let (ambiguous, optional, forced) = alternatives(map);
        println!("{} -> {} | LCS={} | edits={} | forced={} | ambiguous={} | optionally new={} | paths={}",
            revs[0].name,revs[1].name,map.length,
            revs[0].lines.len()+revs[1].lines.len()-2*map.length,
            forced,ambiguous,optional,
            if count_paths(map,&revs[0].lines,&revs[1].lines) == u64::MAX {
                "at least 2^64 - 1".to_string()
            } else { count_paths(map,&revs[0].lines,&revs[1].lines).to_string() });
        let chosen = best_path(map, &revs[0].lines, &revs[1].lines);
        for (j, line) in revs[1].lines.iter().enumerate() {
            let status = if map.inserted[j] && map.parents[j].is_empty() {
                "new"
            } else if map.inserted[j] || map.parents[j].len() > 1 {
                "ambiguous"
            } else {
                "forced"
            };
            let choice = chosen
                .iter()
                .find(|(_, target)| *target == j)
                .map(|(i, _)| format!("{}", i + 1))
                .unwrap_or_else(|| "-".into());
            println!(
                "{:4} {:9} chosen={:>4} parents={:>3} | {}",
                j + 1,
                status,
                choice,
                map.parents[j].len(),
                line.display()
            );
        }
    }
    Ok(())
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    if let Err(error) = run(&args) {
        let _ = writeln!(io::stderr(), "{error}");
        std::process::exit(2);
    }
}
