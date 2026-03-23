

import { useEffect, useRef, useState } from "react";
import axios from "axios";
import { Room, RoomEvent } from "livekit-client";

export default function App() {
  const [sessionData, setSessionData] = useState(null);
  const [messages, setMessages] = useState([]);
  const roomRef = useRef(null);

  useEffect(() => {
    const fetchToken = async () => {
      try {
        // Fixed Bug: Using 127.0.0.1 forces IPv4 routing. Port 8001 avoids stale process conflicts.
        const res = await axios.get("http://127.0.0.1:8000/get-token");
        setSessionData(res.data);
      } catch (err) {
        console.error("Token fetch failed", err);
      }
    };
    fetchToken();
  }, []);

  useEffect(() => {
    if (!sessionData) return;

    let isMounted = true;

    const startSession = async () => {
      if (roomRef.current) return;

      const room = new Room();
      roomRef.current = room;

      room.on(RoomEvent.TrackSubscribed, (track) => {
        if (track.kind === "audio") {
          // Identify the audio element reliably to avoid memory leaks
          const element = track.attach();
          element.id = `audio-${track.sid}`;
          document.body.appendChild(element);
        }
      });

      // CLEANUP DOM TAGS ON UNSUBSCRIBE TO PREVENT ECHO
      room.on(RoomEvent.TrackUnsubscribed, (track) => {
        track.detach();
        const element = document.getElementById(`audio-${track.sid}`);
        if (element) {
          element.remove();
        }
      });

      // LISTEN FOR TEXT MESSAGES FROM AGENT
      room.on(RoomEvent.DataReceived, (payload) => {
        try {
          const decoder = new TextDecoder();
          const decodedData = decoder.decode(payload);
          const msg = JSON.parse(decodedData);
          
          setMessages((prev) => [...prev, msg]);
        } catch (e) {
          console.error("Invalid data received:", e);
        }
      });

      try {
        await room.connect("ws://localhost:7880", sessionData.token);
        if (!isMounted) {
          room.disconnect();
          return;
        }
        console.log("🚀 Connected to:", room.name);
        await room.localParticipant.setMicrophoneEnabled(true);
      } catch (e) {
        console.error("Room connection error", e);
      }
    };

    startSession();

    return () => {
      isMounted = false;
      if (roomRef.current) {
        roomRef.current.disconnect();
        roomRef.current = null;
      }
    };
  }, [sessionData]);

  return (
    <div style={{ padding: "50px", textAlign: "center", fontFamily: "sans-serif" }}>
      <h1>LiveKit Voice Bot</h1>
      <p>{sessionData ? `Connected to ${sessionData.room}` : "Connecting..."}</p>

      <div style={{
        marginTop: "30px", border: "1px solid #ccc", padding: "15px",
        height: "400px", overflowY: "auto", textAlign: "left", background: "#f9f9f9"
      }}>
        {messages.map((msg, i) => (
          <div key={i} style={{ 
            marginBottom: "10px", 
            color: msg.sender === "User" ? "#007bff" : "#28a745" 
          }}>
            <b>{msg.sender}:</b> {msg.text}
          </div>
        ))}
      </div>
    </div>
  );
}