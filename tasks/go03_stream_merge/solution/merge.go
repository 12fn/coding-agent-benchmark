package stream

import (
	"context"
	"sync"
)

func Merge(ctx context.Context, inputs ...<-chan Event) <-chan Event {
	output := make(chan Event)
	if ctx.Err() != nil {
		close(output)
		return output
	}

	var copies sync.WaitGroup
	for _, input := range inputs {
		if input == nil {
			continue
		}
		copies.Go(func() {
			for {
				select {
				case <-ctx.Done():
					return
				case event, ok := <-input:
					if !ok {
						return
					}
					select {
					case <-ctx.Done():
						return
					case output <- event:
					}
				}
			}
		})
	}
	go func() {
		copies.Wait()
		close(output)
	}()
	return output
}
