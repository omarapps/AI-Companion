# RFC-012: Vision Routing & Image Analysis Strategy

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-08  
> **Scope:** Phase 3

---

## Summary

This RFC defines how images are processed and routed to vision-capable LLMs, including the decision on OCR approach and image optimization strategies.

---

## Motivation

Users will send images for different purposes:
1. **"What's in this image?"** → General description
2. **"Read the text"** → OCR from screenshots or documents
3. **"What's wrong with this code?"** → Screenshot analysis
4. **"Compare these two images"** → Multi-image analysis

Each requires vision-capable models, but the cost of Vision API calls is higher than text. We need smart routing and optimization.

---

## Design

### Why Vision LLMs Instead of Traditional OCR

| Factor | Traditional OCR (Tesseract) | Vision LLMs (GPT-4o) |
|---|---|---|
| Arabic text | Poor accuracy | Excellent |
| Layout understanding | None | Understands structure |
| Context awareness | None | Can answer questions |
| Handwriting | Very poor | Good |
| Cost | Free (local) | ~$0.01–0.03 per image |
| Speed | ~1s | ~3–8s |

**Decision:** Use Vision LLMs as primary OCR. Traditional OCR is only a fallback for when APIs are down.

### Image Routing Logic

```python
async def route_image(image: ProcessedImage, prompt: str) -> str:
    """Select the best model for this image analysis."""
    
    # 1. User specified model → use it (if vision-capable)
    # 2. Default vision model from config
    # 3. Fallback chain for vision
    
    VISION_MODELS = [
        "gpt-4o",           # Best overall, great Arabic OCR
        "gemini-pro-vision", # Good alternative, sometimes cheaper
        "claude-sonnet-4-20250514",     # If vision-capable
    ]
    
    for model in VISION_MODELS:
        if await is_model_available(model):
            return model
    
    raise NoVisionModelError("No vision-capable model available")
```

### Cost Optimization

```python
def optimize_for_cost(image: ProcessedImage, detail_level: str = "auto") -> str:
    """Choose detail level based on the task to minimize cost."""
    
    if detail_level == "auto":
        # Small images or simple questions → low detail (cheaper)
        if image.width * image.height < 512 * 512:
            return "low"
        # OCR or detailed analysis → high detail
        return "high"
    
    return detail_level

# Cost reference (GPT-4o):
# low detail:  ~85 tokens  ($0.00085)
# high detail: ~765 tokens ($0.00765) per 512×512 tile
```

### Multi-Image Support

For messages with multiple images:
```python
content = [
    {"type": "text", "text": user_prompt},
    {"type": "image_url", "image_url": {"url": base64_img_1, "detail": "high"}},
    {"type": "image_url", "image_url": {"url": base64_img_2, "detail": "high"}},
]
```

### Screenshot Paste Support

Frontend detects clipboard paste events containing images:
```typescript
document.addEventListener('paste', (event: ClipboardEvent) => {
  const items = event.clipboardData?.items || [];
  for (const item of items) {
    if (item.type.startsWith('image/')) {
      const blob = item.getAsFile();
      if (blob) {
        handleImageAttachment(blob, 'screenshot.png');
      }
    }
  }
});
```

---

## Decision

Use **Vision LLMs (GPT-4o primary)** for all image analysis including OCR. No traditional OCR dependency. Optimize costs with automatic detail-level selection. Support multi-image messages and clipboard paste. Resize images before sending to stay within API limits and reduce costs.
