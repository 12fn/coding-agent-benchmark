package stream

import (
	"context"
	"testing"
	"time"
)

func TestIdleFirstInputDoesNotHoldUpSecond(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	idle := make(chan Event)
	active := make(chan Event, 1)
	active <- Event{Source: "sync", Sequence: 7}
	close(active)
	out := Merge(ctx, idle, active)
	select {
	case event := <-out:
		if Format(event) != "sync#7" {
			t.Fatalf("event = %#v", event)
		}
	case <-time.After(300 * time.Millisecond):
		t.Fatal("active source could not progress")
	}
}
