import React, { useState } from "react";
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  ScrollView,
  ActivityIndicator,
  Alert,
} from "react-native";
import { initSession } from "../services/api";

export default function BirthDetailsScreen({ navigation }) {
  const [dob, setDob] = useState("11/03/1996");
  const [tob, setTob] = useState("00:58");
  const [location, setLocation] = useState("");
  const [loading, setLoading] = useState(false);

  const parseDob = (str) => {
    const parts = str.trim().split("/");
    if (parts.length !== 3) return null;
    const [d, m, y] = parts.map(Number);
    if (!d || !m || !y || d < 1 || d > 31 || m < 1 || m > 12 || y < 1900 || y > 2100) return null;
    return { day: d, month: m, year: y };
  };

  const parseTob = (str) => {
    const match = str.trim().match(/^(\d{1,2}):(\d{2})$/);
    if (!match) return null;
    const h = Number(match[1]);
    const m = Number(match[2]);
    if (h < 0 || h > 23 || m < 0 || m > 59) return null;
    return { hour: h, minute: m };
  };

  const handleSubmit = async () => {
    const dateObj = parseDob(dob);
    if (!dateObj) {
      Alert.alert("Invalid Date", "Please enter date as DD/MM/YYYY (e.g. 11/03/1996).");
      return;
    }
    const timeObj = parseTob(tob);
    if (!timeObj) {
      Alert.alert("Invalid Time", "Please enter time in 24-hour format HH:MM (e.g. 14:30 or 00:58).");
      return;
    }
    if (!location.trim()) {
      Alert.alert("Missing Location", "Please enter your place of birth.");
      return;
    }

    setLoading(true);
    try {
      const result = await initSession({
        ...dateObj,
        ...timeObj,
        location: location.trim(),
      });
      navigation.navigate("Chat", {
        sessionId: result.session_id,
        initialReading: result.initial_reading,
        place: result.place,
        astroData: result.astro_data,
      });
    } catch (err) {
      Alert.alert("Error", err.message || "Could not connect to the astrology server.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <ScrollView contentContainerStyle={styles.container} keyboardShouldPersistTaps="handled">
      <Text style={styles.subtitle}>
        Enter your birth details to receive your{"\n"}personalised Vedic birth chart reading
      </Text>

      <Text style={styles.label}>Date of Birth</Text>
      <TextInput
        style={styles.input}
        placeholder="DD/MM/YYYY  e.g. 11/03/1996"
        placeholderTextColor="#8866aa"
        value={dob}
        onChangeText={setDob}
        keyboardType="numeric"
        maxLength={10}
      />

      <Text style={styles.label}>Time of Birth (24-hour)</Text>
      <TextInput
        style={styles.input}
        placeholder="HH:MM  e.g. 14:30 or 00:58"
        placeholderTextColor="#8866aa"
        value={tob}
        onChangeText={setTob}
        keyboardType="numeric"
        maxLength={5}
      />

      <Text style={styles.label}>Place of Birth</Text>
      <TextInput
        style={styles.input}
        placeholder="e.g. Mumbai, India"
        placeholderTextColor="#8866aa"
        value={location}
        onChangeText={setLocation}
        autoCorrect={false}
      />

      <TouchableOpacity
        style={[styles.submitButton, loading && styles.submitButtonDisabled]}
        onPress={handleSubmit}
        disabled={loading}
      >
        {loading ? (
          <ActivityIndicator color="#0d0020" size="small" />
        ) : (
          <Text style={styles.submitButtonText}>✦  Reveal My Chart  ✦</Text>
        )}
      </TouchableOpacity>

      {loading && (
        <Text style={styles.loadingText}>
          Consulting the stars…{"\n"}This may take a few moments.
        </Text>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flexGrow: 1,
    backgroundColor: "#0d0020",
    padding: 24,
    paddingTop: 32,
  },
  subtitle: {
    color: "#c8a0e8",
    fontSize: 15,
    textAlign: "center",
    marginBottom: 32,
    lineHeight: 22,
  },
  label: {
    color: "#f0c040",
    fontSize: 14,
    fontWeight: "600",
    marginBottom: 8,
    letterSpacing: 0.5,
    textTransform: "uppercase",
  },
  input: {
    backgroundColor: "#1e0840",
    borderRadius: 10,
    borderWidth: 1,
    borderColor: "#6633aa",
    paddingVertical: 14,
    paddingHorizontal: 16,
    color: "#e8d0ff",
    fontSize: 16,
    marginBottom: 20,
  },
  submitButton: {
    backgroundColor: "#f0c040",
    borderRadius: 12,
    paddingVertical: 16,
    alignItems: "center",
    marginTop: 12,
    marginBottom: 16,
  },
  submitButtonDisabled: {
    opacity: 0.6,
  },
  submitButtonText: {
    color: "#0d0020",
    fontSize: 16,
    fontWeight: "700",
    letterSpacing: 0.5,
  },
  loadingText: {
    color: "#c8a0e8",
    textAlign: "center",
    fontSize: 13,
    lineHeight: 20,
    marginTop: 8,
  },
});
