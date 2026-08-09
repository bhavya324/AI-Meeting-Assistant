/**
 * Audio capture hook wrapping the audio capture service.
 */
import { useState, useCallback } from 'react';
import audioCaptureService from '../services/audioCapture';

export function useAudioCapture(onChunk) {
  const [isCapturing, setIsCapturing] = useState(false);

  const startCapture = useCallback(async () => {
    const success = await audioCaptureService.startCapture(onChunk);
    setIsCapturing(success);
    return success;
  }, [onChunk]);

  const stopCapture = useCallback(() => {
    audioCaptureService.stopCapture();
    setIsCapturing(false);
  }, []);

  return { isCapturing, startCapture, stopCapture };
}

export default useAudioCapture;
