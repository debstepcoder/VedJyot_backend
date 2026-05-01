// For Android emulator, use 10.0.2.2 to reach host machine localhost
// For physical device, replace with your machine's local IP (e.g. 192.168.1.x)
const BASE_URL = "http://10.0.2.2:8000";

export async function initSession({ day, month, year, hour, minute, location }) {
  const response = await fetch(`${BASE_URL}/api/init`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ day, month, year, hour, minute, location }),
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.detail || "Failed to initialise session.");
  }

  return data;
}

export async function sendMessage(sessionId, message) {
  const response = await fetch(`${BASE_URL}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, message }),
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.detail || "Failed to get a response.");
  }

  return data;
}
