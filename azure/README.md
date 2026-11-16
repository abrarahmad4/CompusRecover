# CampusRecover — Azure Cloud Integration

This directory contains cloud integration utilities designed for **Phase 2 & Phase 3** deployment on Microsoft Azure.

## Prepared Capabilities
1. **Azure Blob Storage (Item Photographs):**
   - Storing uploaded photos of lost and found items in an Azure Blob Storage container (`campusrecover-item-images`).
   - Secure URL generation for viewing items on the frontend without exposing storage account access keys.
2. **Local Fallback:**
   - When Azure credentials are not set in `.env`, the system safely falls back to local static image storage in `frontend/static/images/uploads/`.
