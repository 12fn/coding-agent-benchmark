package dispatch

import "testing"

func TestManifestWithByteLimit(t *testing.T) {
	data, err := Manifest([]Record{{"a", "1", 6}, {"a", "2", 5}}, 5, 10)
	want := `[{"tenant":"a","ids":["1"],"bytes":6},{"tenant":"a","ids":["2"],"bytes":5}]`
	if err != nil || string(data) != want {
		t.Fatalf("manifest=%s err=%v", data, err)
	}
}
