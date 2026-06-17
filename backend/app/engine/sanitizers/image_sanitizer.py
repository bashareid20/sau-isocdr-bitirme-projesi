"""
IsoCDR Image Sanitizer
Strips metadata, re-encodes images to remove hidden payloads.
"""

import io
import logging
from pathlib import Path

from app.engine.sanitizers.base import BaseSanitizer
from app.models.schemas import ThreatDetail, ThreatReport, ThreatSeverity, ThreatType

logger = logging.getLogger(__name__)


class ImageSanitizer(BaseSanitizer):
    SUPPORTED_EXTENSIONS = [".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tiff"]
    SUPPORTED_MIMES = ["image/png", "image/jpeg", "image/gif", "image/bmp", "image/tiff"]

    async def sanitize(self, input_path: Path, output_path: Path) -> ThreatReport:
        self.threats_found = []
        try:
            from PIL import Image
            from PIL.ExifTags import TAGS

            img = Image.open(input_path)

            # Check for EXIF data
            exif_data = {}
            if hasattr(img, '_getexif') and img._getexif():
                exif_data = img._getexif()
                self.add_threat(ThreatDetail(
                    threat_type=ThreatType.METADATA,
                    severity=ThreatSeverity.LOW,
                    description=f"EXIF metadata with {len(exif_data)} fields stripped",
                    location="Image EXIF", action_taken="removed",
                ))

            # Check for suspicious metadata
            if img.info:
                suspicious_keys = [k for k in img.info.keys()
                                   if isinstance(k, str) and any(s in k.lower()
                                   for s in ["script", "exec", "eval", "xml"])]
                if suspicious_keys:
                    self.add_threat(ThreatDetail(
                        threat_type=ThreatType.HIDDEN_CONTENT,
                        severity=ThreatSeverity.MEDIUM,
                        description=f"Suspicious metadata keys: {suspicious_keys}",
                        location="Image metadata", action_taken="removed",
                    ))

            # Check image size for steganography indicators
            raw_size = input_path.stat().st_size
            pixel_count = img.size[0] * img.size[1]
            expected_size = pixel_count * len(img.getbands()) * 1.2
            if raw_size > expected_size * 3:
                self.add_threat(ThreatDetail(
                    threat_type=ThreatType.HIDDEN_CONTENT,
                    severity=ThreatSeverity.MEDIUM,
                    description="File size anomaly - possible hidden data",
                    location="Image data", action_taken="removed_via_reencode",
                ))

            # Re-encode: creates a new clean image without metadata
            clean_img = Image.new(img.mode, img.size)
            clean_img.putdata(list(img.getdata()))

            # Determine output format
            fmt = img.format or "PNG"
            if fmt.upper() == "JPEG" or input_path.suffix.lower() in [".jpg", ".jpeg"]:
                clean_img = clean_img.convert("RGB")
                clean_img.save(output_path, format="JPEG", quality=95)
            elif fmt.upper() == "GIF":
                clean_img.save(output_path, format="GIF")
            else:
                clean_img.save(output_path, format="PNG")

            img.close()
            clean_img.close()

        except ImportError:
            logger.warning("Pillow not available, copying file as-is")
            import shutil
            shutil.copy2(input_path, output_path)
        except Exception as e:
            logger.error(f"Image sanitization error: {e}")
            raise RuntimeError(f"Image sanitization failed: {e}")

        return self.get_threat_report()
