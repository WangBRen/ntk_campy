"""
GPU Detection Utility
Detects available GPUs for hardware-accelerated video encoding
"""

import subprocess
import platform
import logging
import re
from typing import List, Dict


class GPUDetector:
    """Detect and enumerate available GPUs for video encoding"""
    
    def __init__(self):
        self.system = platform.system()
        self._cached_gpus = None
    
    def detect_gpus(self) -> List[Dict[str, any]]:
        """
        Detect all available GPUs
        Returns list of GPU dictionaries with keys: id, name, type, memory
        """
        if self._cached_gpus is not None:
            return self._cached_gpus
        
        gpus = []
        
        # Always add CPU option
        gpus.append({
            'id': -1,
            'name': 'CPU (No GPU)',
            'type': 'cpu',
            'memory': None,
            'encoder': 'libx264/libx265'
        })
        
        # Detect Nvidia GPUs
        nvidia_gpus = self._detect_nvidia()
        gpus.extend(nvidia_gpus)
        
        # Detect AMD GPUs
        amd_gpus = self._detect_amd()
        gpus.extend(amd_gpus)
        
        # Detect Intel GPUs
        intel_gpus = self._detect_intel()
        gpus.extend(intel_gpus)
        
        self._cached_gpus = gpus
        logging.info(f"Detected {len(gpus)} GPU options (including CPU)")
        
        return gpus
    
    def _detect_nvidia(self) -> List[Dict[str, any]]:
        """Detect Nvidia GPUs using nvidia-smi"""
        gpus = []
        
        try:
            # Try to run nvidia-smi
            result = subprocess.run(
                ['nvidia-smi', '--query-gpu=index,name,memory.total', '--format=csv,noheader,nounits'],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                for line in lines:
                    if line.strip():
                        parts = [p.strip() for p in line.split(',')]
                        if len(parts) >= 3:
                            gpu_id = int(parts[0])
                            gpu_name = parts[1]
                            memory_mb = int(parts[2])
                            
                            gpus.append({
                                'id': gpu_id,
                                'name': f"{gpu_name} ({memory_mb} MB)",
                                'type': 'nvidia',
                                'memory': memory_mb,
                                'encoder': 'h264_nvenc/hevc_nvenc'
                            })
                            
                logging.info(f"Detected {len(gpus)} Nvidia GPU(s)")
        
        except (FileNotFoundError, subprocess.TimeoutExpired, subprocess.CalledProcessError) as e:
            logging.debug(f"nvidia-smi not available or failed: {e}")
        except Exception as e:
            logging.warning(f"Error detecting Nvidia GPUs: {e}")
        
        return gpus
    
    def _detect_amd(self) -> List[Dict[str, any]]:
        """Detect AMD GPUs"""
        gpus = []
        
        try:
            if self.system == 'Linux':
                # Try lspci to detect AMD GPUs
                result = subprocess.run(
                    ['lspci'],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                
                if result.returncode == 0:
                    lines = result.stdout.split('\n')
                    amd_count = 0
                    
                    for line in lines:
                        if 'VGA' in line and ('AMD' in line or 'ATI' in line or 'Radeon' in line):
                            # Extract GPU name
                            match = re.search(r':\s+(.+)$', line)
                            gpu_name = match.group(1).strip() if match else "AMD GPU"
                            
                            gpus.append({
                                'id': amd_count,
                                'name': gpu_name,
                                'type': 'amd',
                                'memory': None,
                                'encoder': 'h264_amf/hevc_amf'
                            })
                            amd_count += 1
                    
                    if amd_count > 0:
                        logging.info(f"Detected {amd_count} AMD GPU(s)")
            
            elif self.system == 'Windows':
                # On Windows, try wmic
                result = subprocess.run(
                    ['wmic', 'path', 'win32_VideoController', 'get', 'name'],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                
                if result.returncode == 0:
                    lines = result.stdout.strip().split('\n')[1:]  # Skip header
                    amd_count = 0
                    
                    for line in lines:
                        line = line.strip()
                        if ('AMD' in line or 'ATI' in line or 'Radeon' in line) and line:
                            gpus.append({
                                'id': amd_count,
                                'name': line,
                                'type': 'amd',
                                'memory': None,
                                'encoder': 'h264_amf/hevc_amf'
                            })
                            amd_count += 1
                    
                    if amd_count > 0:
                        logging.info(f"Detected {amd_count} AMD GPU(s)")
        
        except Exception as e:
            logging.debug(f"Error detecting AMD GPUs: {e}")
        
        return gpus
    
    def _detect_intel(self) -> List[Dict[str, any]]:
        """Detect Intel GPUs (integrated graphics)"""
        gpus = []
        
        try:
            if self.system == 'Linux':
                # Try lspci to detect Intel GPUs
                result = subprocess.run(
                    ['lspci'],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                
                if result.returncode == 0:
                    lines = result.stdout.split('\n')
                    intel_count = 0
                    
                    for line in lines:
                        if 'VGA' in line and 'Intel' in line:
                            # Extract GPU name
                            match = re.search(r':\s+(.+)$', line)
                            gpu_name = match.group(1).strip() if match else "Intel GPU"
                            
                            gpus.append({
                                'id': intel_count,
                                'name': gpu_name,
                                'type': 'intel',
                                'memory': None,
                                'encoder': 'h264_qsv/hevc_qsv'
                            })
                            intel_count += 1
                    
                    if intel_count > 0:
                        logging.info(f"Detected {intel_count} Intel GPU(s)")
            
            elif self.system == 'Windows':
                # On Windows, try wmic
                result = subprocess.run(
                    ['wmic', 'path', 'win32_VideoController', 'get', 'name'],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                
                if result.returncode == 0:
                    lines = result.stdout.strip().split('\n')[1:]  # Skip header
                    intel_count = 0
                    
                    for line in lines:
                        line = line.strip()
                        if 'Intel' in line and line:
                            gpus.append({
                                'id': intel_count,
                                'name': line,
                                'type': 'intel',
                                'memory': None,
                                'encoder': 'h264_qsv/hevc_qsv'
                            })
                            intel_count += 1
                    
                    if intel_count > 0:
                        logging.info(f"Detected {intel_count} Intel GPU(s)")
        
        except Exception as e:
            logging.debug(f"Error detecting Intel GPUs: {e}")
        
        return gpus
    
    def get_gpu_by_id(self, gpu_id: int, gpu_type: str = None) -> Dict[str, any]:
        """
        Get GPU info by ID and type
        Returns None if not found
        """
        gpus = self.detect_gpus()
        
        for gpu in gpus:
            if gpu['id'] == gpu_id:
                if gpu_type is None or gpu['type'] == gpu_type:
                    return gpu
        
        return None
    
    def clear_cache(self):
        """Clear cached GPU detection results"""
        self._cached_gpus = None


