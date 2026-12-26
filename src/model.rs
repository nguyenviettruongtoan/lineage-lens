use std::collections::BTreeSet;
use std::fs;
use std::path::Path;

pub type Origins = BTreeSet<(usize, usize)>;

#[derive(Clone, Debug)]
pub struct Line {
    pub text: String,
    pub ends_with_newline: bool,
}

impl Line {
    pub fn display(&self) -> &str {
        &self.text
    }
}

impl PartialEq for Line {
    fn eq(&self, other: &Self) -> bool {
        self.text == other.text && self.ends_with_newline == other.ends_with_newline
    }
}
impl Eq for Line {}

pub struct Revision {
    pub name: String,
    pub lines: Vec<Line>,
}

pub fn read(path: &str) -> Result<Revision, String> {
    let bytes = fs::read(path).map_err(|err| format!("{path}: {err}"))?;
    if bytes.len() > 2_000_000 {
        return Err(format!("{path}: exceeds 2 MB"));
    }
    let content = String::from_utf8(bytes).map_err(|_| format!("{path}: expected UTF-8"))?;
    let mut lines = Vec::new();
    for part in content.split_inclusive('\n') {
        let has_newline = part.ends_with('\n');
        let text = part.strip_suffix('\n').unwrap_or(part).to_owned();
        lines.push(Line {
            text,
            ends_with_newline: has_newline,
        });
    }
    Ok(Revision {
        name: Path::new(path)
            .file_name()
            .unwrap_or_default()
            .to_string_lossy()
            .into_owned(),
        lines,
    })
}

pub fn self_origins(revision: &Revision, version: usize) -> Vec<Origins> {
    (0..revision.lines.len())
        .map(|index| BTreeSet::from([(version, index + 1)]))
        .collect()
}
