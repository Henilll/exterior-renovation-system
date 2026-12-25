# Limitations

- A photo alone cannot establish real dimensions. Reference measurements assume an axis aligned plane. Measure other planes independently and verify on site.
- Local generative edits can change geometry inside selected regions; inspect each result. Pixels outside the selected regions are preserved. The simulation preserves luminance and optionally tiles a texture but is a visual approximation.
- Catalogue rates and the sample project are illustrative, not current market quotations.
- Background jobs run in the API process and are not resumed after a crash. The rate limiter is local to one process. For multi-instance production use a durable queue, shared limiter, object storage, monitoring and backups.
- Demo accounts are local guest workspaces. Disable demo mode for public deployment and set a strong JWT secret, HTTPS and the exact frontend origin.
- Gemini and Groq vision require an account and are subject to free-tier availability, quotas and data policies. Photos are sent to the chosen provider. Keep billing disabled to avoid paid usage.
- Local models require optional dependencies and first-use downloads. Inference speed depends on available memory and hardware.

Automatic outlines use vision bounding boxes or local OWLv2 detections with OpenCV contour refinement. They can miss or mislabel parts, and some proposals fall back to rectangles. Review labels and outlines before confirming them. Live provider calls and local generative models require separate verification on the target machine.
