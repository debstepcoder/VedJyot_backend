import React, { useState, useRef, useEffect } from "react";
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  FlatList,
  StyleSheet,
  KeyboardAvoidingView,
  Platform,
  ActivityIndicator,
  Alert,
} from "react-native";
import Markdown from "react-native-markdown-display";
import { sendMessage } from "../services/api";

export default function ChatScreen({ route }) {
  const { sessionId, initialReading, place } = route.params;

  const [messages, setMessages] = useState([
    {
      id: "0",
      role: "assistant",
      text: `📍 Birth chart loaded for:\n${place}\n\n${initialReading}`,
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const flatListRef = useRef(null);

  useEffect(() => {
    if (messages.length > 0) {
      setTimeout(() => flatListRef.current?.scrollToEnd({ animated: true }), 150);
    }
  }, [messages]);

  const handleSend = async () => {
    const text = input.trim();
    if (!text || loading) return;

    const userMsg = { id: Date.now().toString(), role: "user", text };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);

    try {
      const result = await sendMessage(sessionId, text);
      const botMsg = {
        id: (Date.now() + 1).toString(),
        role: "assistant",
        text: result.reply,
      };
      setMessages((prev) => [...prev, botMsg]);
    } catch (err) {
      Alert.alert("Error", err.message || "Failed to get a response.");
    } finally {
      setLoading(false);
    }
  };

  const renderItem = ({ item }) => {
    const isUser = item.role === "user";
    return (
      <View style={[styles.messageRow, isUser ? styles.userRow : styles.botRow]}>
        {!isUser && <Text style={styles.avatar}>✦</Text>}
        <View style={[styles.bubble, isUser ? styles.userBubble : styles.botBubble]}>
          {isUser ? (
            <Text style={styles.userText}>{item.text}</Text>
          ) : (
            <Markdown style={markdownStyles}>{item.text}</Markdown>
          )}
        </View>
      </View>
    );
  };

  return (
    <KeyboardAvoidingView
      style={styles.container}
      behavior={Platform.OS === "ios" ? "padding" : "height"}
      keyboardVerticalOffset={90}
    >
      <FlatList
        ref={flatListRef}
        data={messages}
        renderItem={renderItem}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.listContent}
        onContentSizeChange={() => flatListRef.current?.scrollToEnd({ animated: true })}
      />

      {loading && (
        <View style={styles.typingRow}>
          <Text style={styles.avatar}>✦</Text>
          <View style={styles.typingBubble}>
            <ActivityIndicator color="#f0c040" size="small" />
            <Text style={styles.typingText}>  Consulting the stars…</Text>
          </View>
        </View>
      )}

      <View style={styles.inputRow}>
        <TextInput
          style={styles.input}
          placeholder="Ask Jyotish Guru…"
          placeholderTextColor="#8866aa"
          value={input}
          onChangeText={setInput}
          multiline
          returnKeyType="send"
          onSubmitEditing={handleSend}
          blurOnSubmit={false}
        />
        <TouchableOpacity
          style={[styles.sendButton, (loading || !input.trim()) && styles.sendButtonDisabled]}
          onPress={handleSend}
          disabled={loading || !input.trim()}
        >
          <Text style={styles.sendIcon}>➤</Text>
        </TouchableOpacity>
      </View>
    </KeyboardAvoidingView>
  );
}

const markdownStyles = {
  body: { color: "#e8d0ff", fontSize: 15, lineHeight: 22 },
  heading1: { color: "#f0c040", fontSize: 18, fontWeight: "700", marginTop: 8, marginBottom: 4 },
  heading2: { color: "#f0c040", fontSize: 16, fontWeight: "700", marginTop: 8, marginBottom: 4 },
  heading3: { color: "#f0c040", fontSize: 15, fontWeight: "600", marginTop: 6, marginBottom: 2 },
  strong: { color: "#f0c040", fontWeight: "700" },
  em: { color: "#d0b0ff", fontStyle: "italic" },
  bullet_list: { marginLeft: 8 },
  ordered_list: { marginLeft: 8 },
  list_item: { color: "#e8d0ff", fontSize: 15, lineHeight: 22 },
  code_inline: { backgroundColor: "#2d0a55", color: "#f0c040", borderRadius: 4, paddingHorizontal: 4 },
  fence: { backgroundColor: "#2d0a55", borderRadius: 8, padding: 10 },
  blockquote: { borderLeftColor: "#f0c040", borderLeftWidth: 3, paddingLeft: 10, opacity: 0.85 },
  hr: { backgroundColor: "#3d1a66", height: 1, marginVertical: 8 },
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "#0d0020",
  },
  listContent: {
    padding: 16,
    paddingBottom: 8,
  },
  messageRow: {
    flexDirection: "row",
    marginBottom: 14,
    alignItems: "flex-end",
  },
  userRow: {
    justifyContent: "flex-end",
  },
  botRow: {
    justifyContent: "flex-start",
  },
  avatar: {
    color: "#f0c040",
    fontSize: 18,
    marginRight: 6,
    marginBottom: 4,
  },
  bubble: {
    maxWidth: "80%",
    borderRadius: 16,
    paddingVertical: 10,
    paddingHorizontal: 14,
  },
  userBubble: {
    backgroundColor: "#5522aa",
    borderBottomRightRadius: 4,
  },
  botBubble: {
    backgroundColor: "#1e0840",
    borderBottomLeftRadius: 4,
    borderWidth: 1,
    borderColor: "#3d1a66",
  },
  userText: {
    color: "#f0e0ff",
    fontSize: 15,
    lineHeight: 22,
  },
  botText: {
    color: "#e8d0ff",
    fontSize: 15,
    lineHeight: 22,
  },
  typingRow: {
    flexDirection: "row",
    alignItems: "center",
    paddingHorizontal: 16,
    paddingBottom: 8,
  },
  typingBubble: {
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: "#1e0840",
    borderRadius: 16,
    paddingVertical: 10,
    paddingHorizontal: 14,
    borderWidth: 1,
    borderColor: "#3d1a66",
  },
  typingText: {
    color: "#c8a0e8",
    fontSize: 14,
  },
  inputRow: {
    flexDirection: "row",
    alignItems: "flex-end",
    padding: 12,
    borderTopWidth: 1,
    borderTopColor: "#2d0a55",
    backgroundColor: "#0d0020",
  },
  input: {
    flex: 1,
    backgroundColor: "#1e0840",
    borderRadius: 20,
    borderWidth: 1,
    borderColor: "#6633aa",
    paddingVertical: 10,
    paddingHorizontal: 16,
    color: "#e8d0ff",
    fontSize: 15,
    maxHeight: 120,
    marginRight: 10,
  },
  sendButton: {
    backgroundColor: "#f0c040",
    width: 44,
    height: 44,
    borderRadius: 22,
    justifyContent: "center",
    alignItems: "center",
  },
  sendButtonDisabled: {
    opacity: 0.4,
  },
  sendIcon: {
    color: "#0d0020",
    fontSize: 18,
    fontWeight: "bold",
  },
});
