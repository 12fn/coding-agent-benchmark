package worker

import "errors"

var ErrWorkerCount = errors.New("worker count must be positive")

type Result struct {
	Value string
	Err   error
}
