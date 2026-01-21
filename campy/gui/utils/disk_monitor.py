"""
Disk Space Monitor
Monitors available disk space for recording
"""

import os
import shutil
import logging
from typing import Tuple


class DiskMonitor:
    """Monitor disk space availability"""
    
    # Minimum free space requirements (in bytes)
    MIN_FREE_SPACE_GB = 1  # At least 1 GB free
    MIN_FREE_SPACE_BYTES = MIN_FREE_SPACE_GB * 1024 * 1024 * 1024
    
    @staticmethod
    def get_disk_usage(path: str) -> Tuple[int, int, int, float]:
        """
        Get disk usage for path
        
        Args:
            path: Directory path to check
        
        Returns:
            Tuple of (total, used, free, percent_used)
            All sizes in bytes, percent_used as float (0-100)
        """
        try:
            if not os.path.exists(path):
                # Try parent directory
                path = os.path.dirname(path)
                if not os.path.exists(path):
                    return (0, 0, 0, 0.0)
            
            stat = shutil.disk_usage(path)
            total = stat.total
            used = stat.used
            free = stat.free
            percent_used = (used / total * 100) if total > 0 else 0.0
            
            return (total, used, free, percent_used)
        
        except Exception as e:
            logging.error(f"Error checking disk usage for {path}: {e}")
            return (0, 0, 0, 0.0)
    
    @staticmethod
    def check_available_space(path: str, min_free_bytes: int = None) -> Tuple[bool, str]:
        """
        Check if sufficient disk space is available
        
        Args:
            path: Directory path to check
            min_free_bytes: Minimum required free bytes (default: MIN_FREE_SPACE_BYTES)
        
        Returns:
            Tuple of (is_sufficient, error_message)
        """
        if min_free_bytes is None:
            min_free_bytes = DiskMonitor.MIN_FREE_SPACE_BYTES
        
        total, used, free, percent = DiskMonitor.get_disk_usage(path)
        
        if total == 0:
            return (False, f"Cannot access disk at {path}")
        
        if free < min_free_bytes:
            free_gb = free / (1024 ** 3)
            required_gb = min_free_bytes / (1024 ** 3)
            return (
                False, 
                f"Insufficient disk space: {free_gb:.2f} GB available, "
                f"{required_gb:.2f} GB required"
            )
        
        return (True, "")
    
    @staticmethod
    def estimate_recording_size(
        num_cameras: int,
        frame_rate: float,
        duration_seconds: float,
        resolution: Tuple[int, int],
        codec: str = "h264",
        quality: int = 20
    ) -> int:
        """
        Estimate recording file size in bytes
        
        Args:
            num_cameras: Number of cameras
            frame_rate: Recording frame rate
            duration_seconds: Recording duration
            resolution: (width, height) tuple
            codec: Video codec
            quality: Quality setting (0-51, lower is better)
        
        Returns:
            Estimated size in bytes
        """
        width, height = resolution
        pixels_per_frame = width * height
        
        # Rough estimation based on codec and quality
        # These are approximate compression ratios
        if codec == "h264":
            if quality <= 18:
                bits_per_pixel = 0.1  # High quality
            elif quality <= 28:
                bits_per_pixel = 0.05  # Medium quality
            else:
                bits_per_pixel = 0.02  # Low quality
        elif codec == "h265":
            # H.265 is roughly 50% more efficient
            bits_per_pixel = 0.03 if quality <= 28 else 0.01
        else:
            bits_per_pixel = 0.1  # Conservative estimate
        
        # Calculate size
        bits_per_frame = pixels_per_frame * bits_per_pixel
        bytes_per_frame = bits_per_frame / 8
        total_frames = frame_rate * duration_seconds
        size_per_camera = bytes_per_frame * total_frames
        
        # Add 20% overhead for container, metadata, etc.
        total_size = size_per_camera * num_cameras * 1.2
        
        return int(total_size)
    
    @staticmethod
    def format_bytes(bytes_value: int) -> str:
        """
        Format bytes as human-readable string
        
        Args:
            bytes_value: Size in bytes
        
        Returns:
            Formatted string (e.g., "1.5 GB")
        """
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_value < 1024.0:
                return f"{bytes_value:.2f} {unit}"
            bytes_value /= 1024.0
        return f"{bytes_value:.2f} PB"
    
    @staticmethod
    def check_recording_space(
        output_path: str,
        num_cameras: int,
        frame_rate: float,
        duration_seconds: float,
        resolution: Tuple[int, int],
        codec: str = "h264",
        quality: int = 20
    ) -> Tuple[bool, str]:
        """
        Check if sufficient space for recording
        
        Returns:
            Tuple of (is_sufficient, message)
        """
        # Estimate required space
        estimated_size = DiskMonitor.estimate_recording_size(
            num_cameras, frame_rate, duration_seconds, 
            resolution, codec, quality
        )
        
        # Add 50% safety margin
        required_space = int(estimated_size * 1.5)
        
        # Check available space
        total, used, free, percent = DiskMonitor.get_disk_usage(output_path)
        
        if total == 0:
            return (False, f"Cannot access output directory: {output_path}")
        
        if free < required_space:
            return (
                False,
                f"Insufficient disk space:\n"
                f"  Available: {DiskMonitor.format_bytes(free)}\n"
                f"  Required: {DiskMonitor.format_bytes(required_space)}\n"
                f"  Estimated recording size: {DiskMonitor.format_bytes(estimated_size)}"
            )
        
        # Check if disk is getting full (> 90%)
        if percent > 90:
            return (
                False,
                f"Disk is {percent:.1f}% full. Please free up space before recording."
            )
        
        return (True, f"Disk space OK: {DiskMonitor.format_bytes(free)} available")

