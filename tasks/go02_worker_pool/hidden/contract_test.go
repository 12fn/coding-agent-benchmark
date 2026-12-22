package worker

import (
	"context"
	"errors"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

type outcome struct {
	results []Result
	err     error
}

func receive[T any](t *testing.T, ch <-chan T) T {
	t.Helper()
	select {
	case value := <-ch:
		return value
	case <-time.After(time.Second):
		t.Fatal("timed out waiting for worker event")
	}
	var zero T
	return zero
}

func TestEmptyBatch(t *testing.T) {
	results, err := Map(context.Background(), nil, 5, nil)
	if results == nil || len(results) != 0 || err != nil {
		t.Fatalf("empty result = %#v, err = %v", results, err)
	}
}

func TestBadWorkerCount(t *testing.T) {
	for _, workers := range []int{0, -5} {
		results, err := Map(context.Background(), []string{"x"}, workers, nil)
		if results != nil || !errors.Is(err, ErrWorkerCount) {
			t.Fatalf("results=%v, err=%v", results, err)
		}
	}
}

func TestAlreadyCanceled(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	results, err := Map(ctx, []string{"x"}, 1, nil)
	if results != nil || !errors.Is(err, context.Canceled) {
		t.Fatalf("results=%v, err=%v", results, err)
	}
}

func TestBoundedParallelism(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	started := make(chan string, 5)
	release := make(chan struct{})
	done := make(chan outcome, 1)
	var peak, active atomic.Int32
	go func() {
		results, err := Map(ctx, []string{"a", "b", "c", "d", "e"}, 2, func(ctx context.Context, input string) (string, error) {
			n := active.Add(1)
			defer active.Add(-1)
			for old := peak.Load(); n > old && !peak.CompareAndSwap(old, n); old = peak.Load() {
			}
			started <- input
			select {
			case <-ctx.Done():
				return "", ctx.Err()
			case <-release:
			}
			return strings.ToUpper(input), nil
		})
		done <- outcome{results, err}
	}()
	receive(t, started)
	receive(t, started)
	select {
	case unexpected := <-started:
		t.Fatalf("extra callback started while blocked: %s", unexpected)
	case <-time.After(30 * time.Millisecond):
	}
	close(release)
	got := receive(t, done)
	if got.err != nil || len(got.results) != 5 || peak.Load() != 2 {
		t.Fatalf("outcome=%+v, peak=%d", got, peak.Load())
	}
	for index, result := range got.results {
		if result.Value != string("ABCDE"[index]) || result.Err != nil {
			t.Fatalf("result %d: %+v", index, result)
		}
	}
}

func TestRepeatedInputsAndItemErrors(t *testing.T) {
	var calls atomic.Int32
	rejected := errors.New("rejected")
	results, err := Map(context.Background(), []string{"dup", "wrong", "dup"}, 12,
		func(_ context.Context, key string) (string, error) {
			calls.Add(1)
			if key == "wrong" {
				return "partial", rejected
			}
			return key, nil
		})
	if err != nil || len(results) != 3 || calls.Load() != 3 ||
		results[0] != (Result{Value: "dup"}) || results[1] != (Result{Value: "partial", Err: rejected}) ||
		results[2] != (Result{Value: "dup"}) {
		t.Fatalf("results=%+v, err=%v, calls=%d", results, err, calls.Load())
	}
}

func TestCancellationDrainsActiveCallback(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	started := make(chan struct{}, 3)
	observed := make(chan struct{}, 3)
	release := make(chan struct{})
	done := make(chan outcome, 1)
	defer close(release)
	go func() {
		results, err := Map(ctx, []string{"a", "b", "c"}, 1, func(ctx context.Context, input string) (string, error) {
			started <- struct{}{}
			<-ctx.Done()
			observed <- struct{}{}
			<-release
			return input, nil
		})
		done <- outcome{results, err}
	}()
	receive(t, started)
	cancel()
	receive(t, observed)
	select {
	case <-done:
		t.Fatal("returned while a callback was running")
	case <-time.After(25 * time.Millisecond):
	}
	release <- struct{}{}
	got := receive(t, done)
	if got.results != nil || !errors.Is(got.err, context.Canceled) || len(started) != 0 {
		t.Fatalf("outcome=%+v, extra calls=%d", got, len(started))
	}
}

func TestPassesSuppliedContext(t *testing.T) {
	type key struct{}
	ctx := context.WithValue(context.Background(), key{}, "metadata")
	_, err := Map(ctx, []string{"a"}, 1, func(got context.Context, _ string) (string, error) {
		if got != ctx {
			t.Error("callback received a different context")
		}
		return "", nil
	})
	if err != nil {
		t.Fatal(err)
	}
}

func TestJobKeyRemainsStable(t *testing.T) {
	if JobKey("draft/1") != "job:draft/1" {
		t.Fatal("job key changed")
	}
}
