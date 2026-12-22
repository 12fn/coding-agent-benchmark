package dispatch

import "sort"

func Plan(records []Record, maxRecords, maxBytes int) ([]Batch, error) {
	byTenant := make(map[string]*Batch)
	for _, record := range records {
		batch := byTenant[record.Tenant]
		if batch == nil {
			batch = &Batch{Tenant: record.Tenant}
			byTenant[record.Tenant] = batch
		}
		batch.IDs = append(batch.IDs, record.ID)
		batch.Bytes += record.Bytes
	}
	batches := []Batch{}
	for _, batch := range byTenant {
		batches = append(batches, *batch)
	}
	sort.Slice(batches, func(i, j int) bool { return batches[i].Tenant < batches[j].Tenant })
	return batches, nil
}
