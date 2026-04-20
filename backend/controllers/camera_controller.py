"""Camera controller for Prudencio robot."""

import cv2
import asyncio
import numpy as np
from typing import Optional, Dict, Any, Tuple
from enum import Enum
from backend.utils.logger import log_error, debug_print

class CameraMode(Enum):
    """Camera operation modes."""
    NORMAL = "normal"
    NIGHT_VISION = "night_vision"
    HIGH_CONTRAST = "high_contrast"
    THERMAL = "thermal"

class CameraController:
    """Controls robot camera system."""
    
    def __init__(self, camera_index: int = 0):
        self.camera_index = camera_index
        self.camera = None
        self.is_active = False
        self.current_mode = CameraMode.NORMAL
        self.resolution = (640, 480)
        self.fps = 30
        self.brightness = 50
        self.contrast = 50
        self.saturation = 50
        self.zoom_level = 1.0
        self.pan_angle = 0.0
        self.tilt_angle = 0.0
        
    async def initialize(self) -> bool:
        """Initialize camera system."""
        try:
            debug_print(f"Initializing camera {self.camera_index}")
            self.camera = cv2.VideoCapture(self.camera_index)
            
            if not self.camera.isOpened():
                log_error("Failed to open camera")
                return False
            
            # Set initial camera properties
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])
            self.camera.set(cv2.CAP_PROP_FPS, self.fps)
            
            self.is_active = True
            debug_print("Camera initialized successfully")
            return True
        except Exception as e:
            log_error(f"Failed to initialize camera: {e}")
            return False
    
    async def capture_frame(self) -> Optional[np.ndarray]:
        """Capture a single frame from camera."""
        if not self.is_active or not self.camera:
            return None
        
        try:
            ret, frame = self.camera.read()
            if ret:
                return self._process_frame(frame)
            return None
        except Exception as e:
            log_error(f"Failed to capture frame: {e}")
            return None
    
    def _process_frame(self, frame: np.ndarray) -> np.ndarray:
        """Process frame based on current camera mode."""
        try:
            if self.current_mode == CameraMode.NIGHT_VISION:
                # Convert to grayscale and enhance
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                frame = cv2.equalizeHist(frame)
                frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
                
            elif self.current_mode == CameraMode.HIGH_CONTRAST:
                # Increase contrast
                frame = cv2.convertScaleAbs(frame, alpha=1.5, beta=0)
                
            elif self.current_mode == CameraMode.THERMAL:
                # Simulate thermal imaging (simple color mapping)
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                frame = cv2.applyColorMap(gray, cv2.COLORMAP_JET)
            
            # Apply zoom if needed
            if self.zoom_level != 1.0:
                frame = self._apply_zoom(frame)
            
            return frame
        except Exception as e:
            log_error(f"Failed to process frame: {e}")
            return frame
    
    def _apply_zoom(self, frame: np.ndarray) -> np.ndarray:
        """Apply digital zoom to frame."""
        try:
            h, w = frame.shape[:2]
            
            # Calculate crop area
            crop_h = int(h / self.zoom_level)
            crop_w = int(w / self.zoom_level)
            
            # Center crop
            start_y = (h - crop_h) // 2
            start_x = (w - crop_w) // 2
            
            cropped = frame[start_y:start_y + crop_h, start_x:start_x + crop_w]
            
            # Resize back to original size
            zoomed = cv2.resize(cropped, (w, h))
            
            return zoomed
        except Exception as e:
            log_error(f"Failed to apply zoom: {e}")
            return frame
    
    async def set_mode(self, mode: CameraMode) -> bool:
        """Set camera mode."""
        try:
            self.current_mode = mode
            debug_print(f"Camera mode set to {mode.value}")
            return True
        except Exception as e:
            log_error(f"Failed to set camera mode: {e}")
            return False
    
    async def set_resolution(self, width: int, height: int) -> bool:
        """Set camera resolution."""
        try:
            if self.camera:
                self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, width)
                self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            
            self.resolution = (width, height)
            debug_print(f"Camera resolution set to {width}x{height}")
            return True
        except Exception as e:
            log_error(f"Failed to set resolution: {e}")
            return False
    
    async def set_fps(self, fps: int) -> bool:
        """Set camera FPS."""
        try:
            if self.camera:
                self.camera.set(cv2.CAP_PROP_FPS, fps)
            
            self.fps = fps
            debug_print(f"Camera FPS set to {fps}")
            return True
        except Exception as e:
            log_error(f"Failed to set FPS: {e}")
            return False
    
    async def adjust_brightness(self, brightness: int) -> bool:
        """Adjust camera brightness (0-100)."""
        try:
            brightness = max(0, min(100, brightness))
            
            if self.camera:
                self.camera.set(cv2.CAP_PROP_BRIGHTNESS, brightness / 100.0)
            
            self.brightness = brightness
            debug_print(f"Camera brightness set to {brightness}")
            return True
        except Exception as e:
            log_error(f"Failed to adjust brightness: {e}")
            return False
    
    async def adjust_contrast(self, contrast: int) -> bool:
        """Adjust camera contrast (0-100)."""
        try:
            contrast = max(0, min(100, contrast))
            
            if self.camera:
                self.camera.set(cv2.CAP_PROP_CONTRAST, contrast / 100.0)
            
            self.contrast = contrast
            debug_print(f"Camera contrast set to {contrast}")
            return True
        except Exception as e:
            log_error(f"Failed to adjust contrast: {e}")
            return False
    
    async def set_zoom(self, zoom_level: float) -> bool:
        """Set digital zoom level (1.0 = no zoom, 2.0 = 2x zoom)."""
        try:
            zoom_level = max(1.0, min(5.0, zoom_level))  # Limit zoom to 5x
            self.zoom_level = zoom_level
            debug_print(f"Camera zoom set to {zoom_level}x")
            return True
        except Exception as e:
            log_error(f"Failed to set zoom: {e}")
            return False
    
    async def pan_tilt(self, pan_angle: float, tilt_angle: float) -> bool:
        """Control camera pan and tilt (servo control)."""
        try:
            # Limit angles to reasonable ranges
            self.pan_angle = max(-180, min(180, pan_angle))
            self.tilt_angle = max(-90, min(90, tilt_angle))
            
            debug_print(f"Camera pan/tilt set to ({self.pan_angle}, {self.tilt_angle})")
            
            # TODO: Implement actual servo control here
            # This would interface with Arduino servo control
            
            return True
        except Exception as e:
            log_error(f"Failed to control pan/tilt: {e}")
            return False
    
    def get_camera_status(self) -> Dict[str, Any]:
        """Get current camera status."""
        return {
            "is_active": self.is_active,
            "mode": self.current_mode.value,
            "resolution": self.resolution,
            "fps": self.fps,
            "brightness": self.brightness,
            "contrast": self.contrast,
            "saturation": self.saturation,
            "zoom_level": self.zoom_level,
            "pan_angle": self.pan_angle,
            "tilt_angle": self.tilt_angle
        }
    
    async def start_recording(self, filename: str = None) -> bool:
        """Start recording video."""
        try:
            if not filename:
                from datetime import datetime
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"recording_{timestamp}.mp4"
            
            debug_print(f"Starting video recording: {filename}")
            
            # TODO: Implement video recording
            # fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            # self.video_writer = cv2.VideoWriter(filename, fourcc, self.fps, self.resolution)
            
            return True
        except Exception as e:
            log_error(f"Failed to start recording: {e}")
            return False
    
    async def stop_recording(self) -> bool:
        """Stop video recording."""
        try:
            debug_print("Stopping video recording")
            
            # TODO: Implement stop recording
            # if hasattr(self, 'video_writer'):
            #     self.video_writer.release()
            
            return True
        except Exception as e:
            log_error(f"Failed to stop recording: {e}")
            return False
    
    async def shutdown(self):
        """Shutdown camera system."""
        try:
            debug_print("Shutting down camera system")
            
            if self.camera:
                self.camera.release()
                self.camera = None
            
            self.is_active = False
            debug_print("Camera system shutdown complete")
            
        except Exception as e:
            log_error(f"Error during camera shutdown: {e}")
