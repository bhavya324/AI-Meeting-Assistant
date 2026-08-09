/**
 * WebSocket hook for meeting real-time communication.
 */
import { useEffect, useCallback } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import socketService from '../services/socket';
import { addLiveUtterance } from '../features/transcripts/transcriptSlice';
import { setRecordingStatus } from '../features/meetings/meetingSlice';

export function useWebSocket(meetingId) {
  const dispatch = useDispatch();
  const { accessToken } = useSelector(s => s.auth);

  useEffect(() => {
    if (!meetingId || !accessToken) return;

    socketService.connect(meetingId, accessToken);

    const handleTranscriptUpdate = (data) => {
      dispatch(addLiveUtterance(data));
    };

    const handleMeetingStatus = (data) => {
      dispatch(setRecordingStatus(data.status));
    };

    socketService.on('transcript_update', handleTranscriptUpdate);
    socketService.on('meeting_status', handleMeetingStatus);

    return () => {
      socketService.off('transcript_update', handleTranscriptUpdate);
      socketService.off('meeting_status', handleMeetingStatus);
      socketService.disconnect();
    };
  }, [meetingId, accessToken, dispatch]);

  const sendAudio = useCallback((data) => socketService.sendAudio(data), []);
  const sendEvent = useCallback((type, data) => socketService.sendEvent(type, data), []);

  return { sendAudio, sendEvent };
}

export default useWebSocket;
