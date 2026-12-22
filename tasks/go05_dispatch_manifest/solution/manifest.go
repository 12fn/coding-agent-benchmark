package dispatch

import "encoding/json"

func Manifest(records []Record, maxRecords, maxBytes int) ([]byte, error) {
	batches, err := Plan(records, maxRecords, maxBytes)
	if err != nil {
		return nil, err
	}
	return json.Marshal(batches)
}
