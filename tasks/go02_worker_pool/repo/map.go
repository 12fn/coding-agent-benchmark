package worker

import "context"

func Map(ctx context.Context, inputs []string, workers int,
	fn func(context.Context, string) (string, error)) ([]Result, error) {
	if workers < 1 {
		return nil, ErrWorkerCount
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	results := make([]Result, len(inputs))
	for index, item := range inputs {
		value, err := fn(ctx, item)
		if err != nil {
			return nil, err
		}
		results[index] = Result{Value: value}
	}
	return results, nil
}
