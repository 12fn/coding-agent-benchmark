package uptime

import "strconv"

func FormatSeconds(seconds int) string { return strconv.Itoa(seconds) + "s" }
