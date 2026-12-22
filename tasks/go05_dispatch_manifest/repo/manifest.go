package dispatch

import "encoding/json"

func Manifest(records []Record, maxRecords, maxBytes int) ([]byte, error) {
	batches, _ := Plan(records, maxRecords, maxBytes)
	return json.MarshalIndent(batches, "", "  ")
}
