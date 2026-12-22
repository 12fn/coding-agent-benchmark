package size

import "errors"

var ErrSize = errors.New("invalid storage size")

var multipliers = map[string]int64{
	"B": 1, "KiB": 1024, "MiB": 1048576, "GiB": 1073741824,
}
