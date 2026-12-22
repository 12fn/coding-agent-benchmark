package stream

import "context"

func Merge(ctx context.Context, inputs ...<-chan Event) <-chan Event {
	output := make(chan Event)
	go func() {
		defer close(output)
		for _, input := range inputs {
			if input == nil {
				continue
			}
			for {
				select {
				case <-ctx.Done():
					return
				case event, ok := <-input:
					if !ok {
						goto next
					}
					select {
					case <-ctx.Done():
						return
					case output <- event:
					}
				}
			}
		next:
		}
	}()
	return output
}
