package worker

import (
	"context"
	"sync"
)

func Map(ctx context.Context, inputs []string, workers int,
	fn func(context.Context, string) (string, error)) ([]Result, error) {
	if workers < 1 {
		return nil, ErrWorkerCount
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	results := make([]Result, len(inputs))
	jobs := make(chan int)
	var group sync.WaitGroup
	for range min(workers, len(inputs)) {
		group.Go(func() {
			for index := range jobs {
				if ctx.Err() != nil {
					return
				}
				value, err := fn(ctx, inputs[index])
				results[index] = Result{Value: value, Err: err}
			}
		})
	}

dispatch:
	for index := range inputs {
		select {
		case <-ctx.Done():
			break dispatch
		case jobs <- index:
		}
	}
	close(jobs)
	group.Wait()
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	return results, nil
}
