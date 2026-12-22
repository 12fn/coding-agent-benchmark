package dispatch

import (
	"errors"
	"math"
	"reflect"
	"slices"
	"testing"
)

func TestBatchPlanning(t *testing.T) {
	tests := []struct {
		name         string
		input        []Record
		count, bytes int
		want         []Batch
	}{
		{"empty", nil, 1, 1, []Batch{}},
		{"sort and stable group", []Record{{"z", "2", 1}, {"a", "3", 2}, {"z", "1", 3}}, 3, 6,
			[]Batch{{"a", []string{"3"}, 2}, {"z", []string{"2", "1"}, 4}}},
		{"exact budget", []Record{{"a", "x", 1}, {"a", "y", 2}}, 2, 3, []Batch{{"a", []string{"x", "y"}, 3}}},
		{"count split", []Record{{"a", "x", 0}, {"a", "y", 0}, {"a", "z", 0}}, 2, 1,
			[]Batch{{"a", []string{"x", "y"}, 0}, {"a", []string{"z"}, 0}}},
		{"byte split leaves early batch closed", []Record{{"a", "x", 3}, {"a", "y", 3}, {"a", "z", 1}}, 9, 4,
			[]Batch{{"a", []string{"x"}, 3}, {"a", []string{"y", "z"}, 4}}},
		{"ids may repeat", []Record{{"a", "x", 1}, {"a", "x", 2}}, 2, 3, []Batch{{"a", []string{"x", "x"}, 3}}},
		{"no integer overflow", []Record{{"a", "max", math.MaxInt}, {"a", "one", 1}}, 2, math.MaxInt,
			[]Batch{{"a", []string{"max"}, math.MaxInt}, {"a", []string{"one"}, 1}}},
	}
	for _, tc := range tests {
		t.Run(tc.name, func(t *testing.T) {
			before := slices.Clone(tc.input)
			got, err := Plan(tc.input, tc.count, tc.bytes)
			if err != nil || !reflect.DeepEqual(got, tc.want) {
				t.Fatalf("plan=%+v err=%v want=%+v", got, err, tc.want)
			}
			if !slices.Equal(before, tc.input) {
				t.Fatal("input mutated")
			}
		})
	}
}

func TestInvalidRecordMakesPlanAtomic(t *testing.T) {
	for _, invalid := range []Record{{"", "x", 1}, {"a", "", 1}, {"a", "x", -1}, {"a", "x", 6}} {
		records := []Record{{"ok", "ok", 1}, invalid}
		got, err := Plan(records, 3, 5)
		if got != nil || !errors.Is(err, ErrRecord) {
			t.Fatalf("plan=%+v err=%v", got, err)
		}
		data, err := Manifest(records, 3, 5)
		if data != nil || !errors.Is(err, ErrRecord) {
			t.Fatalf("data=%s err=%v", data, err)
		}
	}
}

func TestLimitsTakePrecedence(t *testing.T) {
	data, err := Manifest([]Record{{}}, 0, 1)
	if data != nil || !errors.Is(err, ErrLimits) {
		t.Fatalf("data=%s err=%v", data, err)
	}
	got, err := Plan(nil, 1, -1)
	if got != nil || !errors.Is(err, ErrLimits) {
		t.Fatalf("plan=%+v err=%v", got, err)
	}
}

func TestEmptyCompactManifest(t *testing.T) {
	data, err := Manifest(nil, 1, 1)
	if err != nil || string(data) != "[]" {
		t.Fatalf("data=%s err=%v", data, err)
	}
}

func TestManifestEscapesIDsAndTenants(t *testing.T) {
	data, err := Manifest([]Record{{"a\"", "one\ntwo", 0}}, 1, 1)
	want := `[{"tenant":"a\"","ids":["one\ntwo"],"bytes":0}]`
	if err != nil || string(data) != want {
		t.Fatalf("data=%s err=%v", data, err)
	}
}
