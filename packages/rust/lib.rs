//! The CLOGD conformance vectors, built from `conformance/vectors/*.yaml` by `conformance/build.py`, for implementations'
//! tests. Each vector file is a JSON array of vectors, as `conformance/schema.json` describes them.

/// The vector files, in name order.
pub const VECTOR_FILES: &[&str] = &["core.json", "fields.json", "patterns.json", "spans.json"];

const VECTORS: &[(&str, &str)] = &[
    ("core.json", include_str!("../../conformance/vectors/core.json")),
    ("fields.json", include_str!("../../conformance/vectors/fields.json")),
    ("patterns.json", include_str!("../../conformance/vectors/patterns.json")),
    ("spans.json", include_str!("../../conformance/vectors/spans.json")),
];

/// The vector files, in name order: `(file name, JSON text)`.
pub fn vectors() -> &'static [(&'static str, &'static str)] {
    VECTORS
}

/// The JSON Schema of a vector file.
pub fn schema() -> &'static str {
    include_str!("../../conformance/schema.json")
}

/// The grammar, ISO/IEC 14977 EBNF.
pub fn grammar() -> &'static str {
    include_str!("../../spec/grammar.ebnf")
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Every built file is listed: conformance/build.py writes one JSON file per YAML file.
    #[test]
    fn every_built_file_is_listed() {
        let mut built: Vec<String> = std::fs::read_dir(concat!(env!("CARGO_MANIFEST_DIR"), "/conformance/vectors"))
            .unwrap()
            .filter_map(|e| e.ok()?.file_name().into_string().ok())
            .filter(|n| n.ends_with(".json"))
            .collect();
        built.sort();
        assert_eq!(built, VECTOR_FILES);
        assert_eq!(vectors().iter().map(|(name, _)| *name).collect::<Vec<_>>(), VECTOR_FILES);
    }

    #[test]
    fn every_file_is_a_json_array() {
        for (name, json) in vectors() {
            assert!(json.trim_start().starts_with('['), "{name}");
        }
        assert!(schema().contains("CLOGD conformance vectors"));
        assert!(grammar().contains("Compact Log Directives"));
    }
}
