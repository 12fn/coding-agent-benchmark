package uptime

import "sort"

func Covered(window Span, samples []Span) int {
	if window.End <= window.Start {
		return 0
	}
	clipped := make([]Span, 0, len(samples))
	for _, sample := range samples {
		start := max(window.Start, sample.Start)
		end := min(window.End, sample.End)
		if start < end {
			clipped = append(clipped, Span{Start: start, End: end})
		}
	}
	sort.Slice(clipped, func(i, j int) bool { return clipped[i].Start < clipped[j].Start })
	total, cursor := 0, window.Start
	for _, span := range clipped {
		start := max(cursor, span.Start)
		if span.End > start {
			total += span.End - start
			cursor = span.End
		}
	}
	return total
}
