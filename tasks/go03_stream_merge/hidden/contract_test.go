package stream

import (
	"context"
	"reflect"
	"testing"
	"time"
)

func buffered(events ...Event) chan Event {
	input := make(chan Event, len(events))
	for _, event := range events {
		input <- event
	}
	return input
}

func drain(t *testing.T, out <-chan Event) []Event {
	t.Helper()
	timer := time.NewTimer(time.Second)
	defer timer.Stop()
	var results []Event
	for {
		select {
		case event, ok := <-out:
			if !ok {
				return results
			}
			results = append(results, event)
		case <-timer.C:
			t.Fatal("output did not close")
		}
	}
}

func TestNoInputs(t *testing.T) {
	if results := drain(t, Merge(context.Background())); len(results) != 0 {
		t.Fatal(results)
	}
}

func TestNilInputsAreIgnored(t *testing.T) {
	input := buffered(Event{Source: "a"})
	close(input)
	if got := drain(t, Merge(context.Background(), nil, input, nil)); !reflect.DeepEqual(got, []Event{{Source: "a"}}) {
		t.Fatal(got)
	}
}

func TestEachInputRetainsOrderingAndDuplicates(t *testing.T) {
	a := buffered(Event{"a", 0}, Event{"a", 0}, Event{"a", 2})
	close(a)
	b := buffered(Event{"b", 3}, Event{"b", 1})
	close(b)
	got := map[string][]int{}
	for _, event := range drain(t, Merge(context.Background(), a, b)) {
		got[event.Source] = append(got[event.Source], event.Sequence)
	}
	if !reflect.DeepEqual(got, map[string][]int{"a": {0, 0, 2}, "b": {3, 1}}) {
		t.Fatal(got)
	}
}

func TestWaitsForAllInputs(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	first := buffered()
	close(first)
	second := buffered(Event{Source: "b"})
	out := Merge(ctx, first, second)
	select {
	case event, ok := <-out:
		if !ok || event.Source != "b" {
			t.Fatalf("got %#v, open=%v", event, ok)
		}
	case <-time.After(time.Second):
		t.Fatal("missing buffered value")
	}
	select {
	case <-out:
		t.Fatal("closed while input still open")
	default:
	}
	close(second)
	if got := drain(t, out); len(got) != 0 {
		t.Fatal(got)
	}
}

func TestPreCanceledLeavesInputUntouched(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	input := buffered(Event{Source: "a"})
	if got := drain(t, Merge(ctx, input)); len(got) != 0 || len(input) != 1 {
		t.Fatalf("got=%v, remaining=%d", got, len(input))
	}
	close(input)
}

func TestCancelIdleInputWithoutClosingIt(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	input := make(chan Event)
	output := Merge(ctx, input)
	cancel()
	drain(t, output)
	close(input)
}

func TestCancelWhileConsumerIsIdle(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	input := make(chan Event)
	output := Merge(ctx, input)
	select {
	case input <- Event{Source: "pending"}:
	case <-time.After(time.Second):
		t.Fatal("no input reader")
	}
	cancel()
	// A value already received may race with cancellation, but the output must close.
	if got := drain(t, output); len(got) > 1 {
		t.Fatal(got)
	}
	close(input)
}

func TestAllInputsMayAlreadyBeClosed(t *testing.T) {
	first, second := buffered(), buffered()
	close(first)
	close(second)
	if got := drain(t, Merge(context.Background(), first, second)); len(got) != 0 {
		t.Fatal(got)
	}
}
