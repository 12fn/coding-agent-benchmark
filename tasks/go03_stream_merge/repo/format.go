package stream

import "fmt"

func Format(event Event) string { return fmt.Sprintf("%s#%d", event.Source, event.Sequence) }
