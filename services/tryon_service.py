class TryOnService:
    """Single integration point for swappable AI pose detection, alignment, and generation."""

    def generate(self, person_image_path: str, garment_image_path: str) -> str:
        raise NotImplementedError("AI module will be added in a later step")
