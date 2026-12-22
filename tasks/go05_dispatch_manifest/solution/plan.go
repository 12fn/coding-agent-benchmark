package dispatch

import "sort"

func Plan(records []Record, maxRecords, maxBytes int) ([]Batch, error) {
	if maxRecords < 1 || maxBytes < 1 {
		return nil, ErrLimits
	}

	groups := make(map[string][]Record)
	tenants := []string{}
	for _, record := range records {
		if record.Tenant == "" || record.ID == "" || record.Bytes < 0 || record.Bytes > maxBytes {
			return nil, ErrRecord
		}
		if _, exists := groups[record.Tenant]; !exists {
			tenants = append(tenants, record.Tenant)
		}
		groups[record.Tenant] = append(groups[record.Tenant], record)
	}

	sort.Strings(tenants)
	batches := []Batch{}
	for _, tenant := range tenants {
		current := Batch{Tenant: tenant}
		for _, record := range groups[tenant] {
			if len(current.IDs) == maxRecords || record.Bytes > maxBytes-current.Bytes {
				batches = append(batches, current)
				current = Batch{Tenant: tenant}
			}
			current.IDs = append(current.IDs, record.ID)
			current.Bytes += record.Bytes
		}
		batches = append(batches, current)
	}
	return batches, nil
}
