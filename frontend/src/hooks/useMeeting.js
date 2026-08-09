/**
 * Meeting management hook combining WebSocket and audio capture.
 */
import { useCallback } from 'react';
import { useDispatch } from 'react-redux';
import useWebSocket from './useWebSocket';
import useAudioCapture from './useAudioCapture';
import { setRecordingStatus } from '../features/meetings/meetingSlice';
import { clearLiveUtterances } from '../features/transcripts/transcriptSlice';

export function useMeeting(meetingId) {
  const dispatch = useDispatch();
  const { sendAudio, sendEvent } = useWebSocket(meetingId);

  const onAudioChunk = useCallback((blob) => {
    blob.arrayBuffer().then(buffer => sendAudio(buffer));
  }, [sendAudio]);

  const { isCapturing, startCapture, stopCapture } = useAudioCapture(onAudioChunk);

  const startRecording = useCallback(async () => {
    const success = await startCapture();
    if (success) {
      sendEvent('start_recording');
      dispatch(setRecordingStatus('recording'));
    }
    return success;
  }, [startCapture, sendEvent, dispatch]);

  const stopRecording = useCallback(() => {
    sendEvent('stop_recording');
    stopCapture();
    dispatch(setRecordingStatus('processing'));
  }, [stopCapture, sendEvent, dispatch]);

  return { isCapturing, startRecording, stopRecording };
}

export default useMeeting;
