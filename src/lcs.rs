use crate::model::{Line, Origins};
use std::collections::BTreeSet;

const MAX_CELLS: usize = 12_000_000;

// Indexed by target line. Every possible predecessor is retained;
// insertion is stored separately.
pub struct Mapping {
    pub length: usize,
    pub parents: Vec<Vec<usize>>,
    pub inserted: Vec<bool>,
    pub prefixes: Vec<Vec<u32>>,
}

pub fn analyze(old: &[Line], new: &[Line]) -> Result<Mapping, String> {
    let (n, m) = (old.len(), new.len());
    let cells = (n + 1).checked_mul(m + 1).ok_or("matrix size overflow")?;
    if cells > MAX_CELLS {
        return Err("line matrix exceeds twelve million cells".into());
    }
    let mut prefix = vec![vec![0; m + 1]; n + 1];
    let mut suffix = vec![vec![0; m + 1]; n + 1];
    for i in 0..n {
        for j in 0..m {
            prefix[i + 1][j + 1] = if old[i] == new[j] {
                prefix[i][j] + 1
            } else {
                prefix[i][j + 1].max(prefix[i + 1][j])
            };
        }
    }
    for i in (0..n).rev() {
        for j in (0..m).rev() {
            suffix[i][j] = if old[i] == new[j] {
                suffix[i + 1][j + 1] + 1
            } else {
                suffix[i + 1][j].max(suffix[i][j + 1])
            };
        }
    }
    let length = prefix[n][m] as usize;
    let mut parents = vec![Vec::new(); m];
    let mut inserted = vec![false; m];
    for j in 0..m {
        inserted[j] = (0..=n).any(|i| prefix[i][j] + suffix[i][j + 1] == length as u32);
        for i in 0..n {
            if old[i] == new[j] && prefix[i][j] + 1 + suffix[i + 1][j + 1] == length as u32 {
                parents[j].push(i);
            }
        }
        debug_assert!(inserted[j] || !parents[j].is_empty());
    }
    Ok(Mapping {
        length,
        parents,
        inserted,
        prefixes: prefix,
    })
}

pub fn compose(map: &Mapping, previous: &[Origins], version: usize) -> Vec<Origins> {
    map.parents
        .iter()
        .zip(&map.inserted)
        .enumerate()
        .map(|(j, (parents, inserted))| {
            let mut result = BTreeSet::new();
            for &i in parents {
                result.extend(previous[i].iter().copied());
            }
            if *inserted {
                result.insert((version, j + 1));
            }
            result
        })
        .collect()
}

pub fn best_path(map: &Mapping, old: &[Line], new: &[Line]) -> Vec<(usize, usize)> {
    let (mut i, mut j) = (old.len(), new.len());
    let mut result = Vec::new();
    while i > 0 && j > 0 {
        if old[i - 1] == new[j - 1] && map.prefixes[i][j] == map.prefixes[i - 1][j - 1] + 1 {
            result.push((i - 1, j - 1));
            i -= 1;
            j -= 1;
        } else if map.prefixes[i - 1][j] >= map.prefixes[i][j - 1] {
            i -= 1;
        } else {
            j -= 1;
        }
    }
    result.reverse();
    result
}

pub fn count_paths(map: &Mapping, old: &[Line], new: &[Line]) -> u64 {
    // Number of optimal edit paths including distinct deletion/insertion
    // orders. Saturation prevents overflow for long repeated input.
    let n = old.len();
    let m = new.len();
    let mut current = vec![0u64; m + 1];
    let mut next = vec![0u64; m + 1];
    current[0] = 1;
    for i in 0..=n {
        for j in 0..=m {
            let value = current[j];
            if i < n && map.prefixes[i + 1][j] == map.prefixes[i][j] {
                next[j] = next[j].saturating_add(value);
            }
            if j < m && map.prefixes[i][j + 1] == map.prefixes[i][j] {
                current[j + 1] = current[j + 1].saturating_add(value);
            }
            if i < n
                && j < m
                && old[i] == new[j]
                && map.prefixes[i + 1][j + 1] == map.prefixes[i][j] + 1
            {
                next[j + 1] = next[j + 1].saturating_add(value);
            }
        }
        if i < n {
            std::mem::swap(&mut current, &mut next);
            next.fill(0);
        }
    }
    current[m]
}

pub fn alternatives(map: &Mapping) -> (usize, usize, usize) {
    let ambiguous = map
        .parents
        .iter()
        .zip(&map.inserted)
        .filter(|(p, extra)| p.len() + usize::from(**extra) > 1)
        .count();
    let unmatched = map.inserted.iter().filter(|&&v| v).count();
    let forced = map
        .parents
        .iter()
        .zip(&map.inserted)
        .filter(|(p, extra)| p.len() == 1 && !**extra)
        .count();
    (ambiguous, unmatched, forced)
}
