// Package clogdspec holds the CLOGD conformance vectors, built from conformance/vectors/*.yaml by conformance/build.py,
// for implementations' tests. Each vector file is a JSON array of vectors, as
// conformance/schema.json describes them.
package clogdspec

import "embed"

//go:embed conformance/vectors/*.json conformance/schema.json spec/grammar.ebnf
var files embed.FS

// VectorFiles lists the vector files, in name order.
var VectorFiles = []string{"core.json", "fields.json", "patterns.json", "spans.json"}

// File is one vector file: its name, such as "core.json", and its JSON.
type File struct {
	Name string
	JSON []byte
}

// Vectors returns the vector files, in name order.
func Vectors() []File {
	out := make([]File, 0, len(VectorFiles))
	for _, name := range VectorFiles {
		out = append(out, File{Name: name, JSON: read("conformance/vectors/" + name)})
	}
	return out
}

// Schema returns the JSON Schema of a vector file.
func Schema() []byte {
	return read("conformance/schema.json")
}

// Grammar returns the grammar, ISO/IEC 14977 EBNF.
func Grammar() string {
	return string(read("spec/grammar.ebnf"))
}

func read(path string) []byte {
	data, err := files.ReadFile(path)
	if err != nil {
		panic(err) // embedded at build time: only a missing VectorFiles entry gets here
	}
	return data
}
