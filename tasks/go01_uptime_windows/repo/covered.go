package uptime

func Covered(window Span, samples []Span) int {
	total := 0
	for _, sample := range samples {
		start := max(window.Start, sample.Start)
		end := min(window.End, sample.End)
		if end > start {
			total += end - start
		}
	}
	return total
}
