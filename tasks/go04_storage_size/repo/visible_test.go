package size

import "testing"

func TestHalfKibibyte(t *testing.T) {
	bytes, err := ParseBytes("0.5 KiB")
	if err != nil || QuotaLabel(bytes) != "512 B" {
		t.Fatalf("bytes=%d err=%v", bytes, err)
	}
}
