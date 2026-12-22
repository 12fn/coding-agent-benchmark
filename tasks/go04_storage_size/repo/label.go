package size

import "strconv"

func QuotaLabel(bytes int64) string { return strconv.FormatInt(bytes, 10) + " B" }
