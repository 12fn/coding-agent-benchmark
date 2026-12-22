package dispatch

import "errors"

var ErrLimits = errors.New("invalid dispatch limits")
var ErrRecord = errors.New("invalid dispatch record")

type Record struct {
	Tenant string
	ID     string
	Bytes  int
}

type Batch struct {
	Tenant string   `json:"tenant"`
	IDs    []string `json:"ids"`
	Bytes  int      `json:"bytes"`
}
