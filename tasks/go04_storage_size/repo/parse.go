package size

import (
	"strconv"
	"strings"
)

func ParseBytes(raw string) (int64, error) {
	value, err := strconv.ParseInt(strings.TrimSpace(raw), 10, 64)
	if err != nil || value < 0 {
		return 0, ErrSize
	}
	return value, nil
}
