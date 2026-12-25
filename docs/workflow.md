# User workflow

Facade Studio guides a user from a house photograph to a downloadable renovation estimate. The user can save a project and return to edit it.

```mermaid
flowchart TD
  A[Open workspace or sign in] --> B[Create project and upload photo]
  B --> C[Detect building parts or draw polygons]
  C --> D[Adjust and confirm regions]
  D --> E[Choose or customize materials]
  E --> F[Compare original and renovation preview]
  E --> G[Calculate or adjust measurements]
  G --> H[Review quantities and edit rates]
  H --> I[Review cost breakdown]
  F --> J[Select preview for report]
  I --> K[Download PDF report]
  J --> K
```

## 1. Create a project and upload a photo

Open the workspace or sign in. Create a project and upload an exterior photograph. The app checks the file and preserves the original image.

## 2. Select building regions

Use **Detect parts** to request suggestions from the configured vision provider or local model. Select the parts to renovate and adjust their polygon points. Use **Draw region** to outline a surface manually. Confirm the regions before assigning finishes.

## 3. Choose materials

Select a surface and choose a finish from the library. Users can add or customize materials and assign different finishes to different regions. The live preview lets users compare the original and the proposed finish.

## 4. Review measurements

Calculate all regions using the suggested scale or a known reference. Users can adjust individual measurements. A single photograph gives approximate dimensions, and perspective can affect the result.

## 5. Edit the estimate

Review quantities and adjust coverage, coats, wastage, material rates and labour rates. Add charges or tax as needed. The estimate updates using these inputs.

## 6. Save and download the report

Select the saved preview or use the live material preview. Review the report and download the PDF with the original image, renovated preview, measurements, quantities and cost breakdown. Save the project to reopen it later.

See the [README screenshots](../README.md#application-screenshots) for the interface and the [calculation guide](calculations.md) for the estimation method.
