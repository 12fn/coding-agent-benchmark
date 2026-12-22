package uptime

import (
	"slices"
	"testing"
)

func TestCoverageContract(t *testing.T) {
	for _, tc := range []struct {
		name    string
		window  Span
		samples []Span
		want    int
	}{
		{"no samples", Span{0, 10}, nil, 0},
		{"clipped", Span{0, 10}, []Span{{-4, 2}, {8, 14}}, 4},
		{"out of order", Span{0, 20}, []Span{{10, 17}, {5, 11}, {1, 3}}, 14},
		{"contained", Span{0, 20}, []Span{{2, 16}, {3, 5}, {2, 16}}, 14},
		{"touching", Span{0, 20}, []Span{{5, 7}, {7, 9}}, 4},
		{"negative", Span{-10, -2}, []Span{{-9, -6}, {-8, -3}}, 6},
		{"outside", Span{0, 5}, []Span{{-3, 0}, {5, 8}}, 0},
		{"invalid samples", Span{0, 20}, []Span{{5, 5}, {7, 4}, {9, 10}}, 1},
		{"invalid window", Span{10, 4}, []Span{{0, 20}}, 0},
		{"empty window", Span{4, 4}, []Span{{0, 20}}, 0},
	} {
		t.Run(tc.name, func(t *testing.T) {
			before := slices.Clone(tc.samples)
			if got := Covered(tc.window, tc.samples); got != tc.want {
				t.Fatalf("covered = %d, want %d", got, tc.want)
			}
			if !slices.Equal(tc.samples, before) {
				t.Fatal("Covered mutated the inputs")
			}
		})
	}
}

func TestDurationLabel(t *testing.T) {
	if got := FormatSeconds(24); got != "24s" {
		t.Fatalf("label = %q", got)
	}
}
