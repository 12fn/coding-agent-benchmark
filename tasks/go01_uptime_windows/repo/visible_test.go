package uptime

import "testing"

func TestCollectorOverlap(t *testing.T) {
	if got := Covered(Span{0, 20}, []Span{{1, 8}, {5, 10}}); got != 9 {
		t.Fatalf("covered = %d, want 9", got)
	}
}
