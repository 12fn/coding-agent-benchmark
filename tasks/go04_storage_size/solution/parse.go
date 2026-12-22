package size

import (
	"math/big"
	"regexp"
	"strings"
)

var sizePattern = regexp.MustCompile(`^([0-9]+(?:\.[0-9]+)?)[ \t]*(B|KiB|MiB|GiB)?$`)

func ParseBytes(raw string) (int64, error) {
	parts := sizePattern.FindStringSubmatch(strings.TrimSpace(raw))
	if parts == nil {
		return 0, ErrSize
	}
	amount, ok := new(big.Rat).SetString(parts[1])
	if !ok {
		return 0, ErrSize
	}
	multiplier := int64(1)
	if parts[2] != "" {
		multiplier = multipliers[parts[2]]
	}
	amount.Mul(amount, new(big.Rat).SetInt64(multiplier))
	if !amount.IsInt() || !amount.Num().IsInt64() {
		return 0, ErrSize
	}
	return amount.Num().Int64(), nil
}
