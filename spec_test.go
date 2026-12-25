package clogdspec

import (
	"encoding/json"
	"path/filepath"
	"reflect"
	"sort"
	"strings"
	"testing"
)

// Every built file is listed: conformance/build.py writes one JSON file per YAML file.
func TestEveryBuiltFileIsListed(t *testing.T) {
	paths, err := filepath.Glob("conformance/vectors/*.json")
	if err != nil {
		t.Fatal(err)
	}
	built := make([]string, 0, len(paths))
	for _, p := range paths {
		built = append(built, filepath.Base(p))
	}
	sort.Strings(built)
	if !reflect.DeepEqual(built, VectorFiles) {
		t.Errorf("built %v, listed %v", built, VectorFiles)
	}
}

func TestEveryFileIsAJSONArray(t *testing.T) {
	for _, f := range Vectors() {
		var vectors []map[string]any
		if err := json.Unmarshal(f.JSON, &vectors); err != nil {
			t.Errorf("%s: %v", f.Name, err)
		}
	}
	if !strings.Contains(string(Schema()), "CLOGD conformance vectors") {
		t.Error("schema")
	}
	if !strings.Contains(Grammar(), "Compact Log Directives") {
		t.Error("grammar")
	}
}
