package worker

import (
	"context"
	"errors"
	"testing"
)

func TestItemFailureDoesNotAbortBatch(t *testing.T) {
	bad := errors.New("bad document")
	results, err := Map(context.Background(), []string{"bad", "good"}, 2,
		func(_ context.Context, key string) (string, error) {
			if key == "bad" {
				return "partial", bad
			}
			return JobKey(key), nil
		})
	if err != nil || len(results) != 2 || results[0].Err != bad ||
		results[0].Value != "partial" || results[1].Value != "job:good" {
		t.Fatalf("results = %#v, err = %v", results, err)
	}
}
