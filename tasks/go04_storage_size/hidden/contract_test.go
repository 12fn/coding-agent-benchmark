package size

import (
	"errors"
	"math"
	"testing"
)

func TestStorageSizes(t *testing.T) {
	for _, tc := range []struct {
		input string
		want  int64
	}{
		{"0", 0}, {"01.000 B", 1}, {"2MiB", 2097152}, {"1.25 GiB", 1342177280},
		{"\u20030.0009765625\tKiB ", 1}, {"9223372036854775807.0 B", math.MaxInt64},
		{"9007199254740993", 9007199254740993}, {"0.000 GiB", 0},
	} {
		t.Run(tc.input, func(t *testing.T) {
			bytes, err := ParseBytes(tc.input)
			if err != nil || bytes != tc.want {
				t.Fatalf("bytes=%d, err=%v, want=%d", bytes, err, tc.want)
			}
		})
	}
}

func TestInvalidStorageSizes(t *testing.T) {
	for _, input := range []string{
		"", "-1", "+1", "1.", ".5 GiB", "1e3 B", "1_000", "1 kb", "1\nB",
		"1\u2003B", "0.1 KiB", "9223372036854775808 B", "8589934592 GiB", "١ B",
	} {
		t.Run(input, func(t *testing.T) {
			bytes, err := ParseBytes(input)
			if bytes != 0 || !errors.Is(err, ErrSize) {
				t.Fatalf("bytes=%d, err=%v", bytes, err)
			}
		})
	}
}
