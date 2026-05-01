import React from "react";
import { NavigationContainer } from "@react-navigation/native";
import { createNativeStackNavigator } from "@react-navigation/native-stack";
import { StatusBar } from "expo-status-bar";
import BirthDetailsScreen from "./screens/BirthDetailsScreen";
import ChatScreen from "./screens/ChatScreen";

const Stack = createNativeStackNavigator();

export default function App() {
  return (
    <NavigationContainer>
      <StatusBar style="light" />
      <Stack.Navigator
        initialRouteName="BirthDetails"
        screenOptions={{
          headerStyle: { backgroundColor: "#1a0533" },
          headerTintColor: "#f0c040",
          headerTitleStyle: { fontWeight: "bold", fontSize: 18 },
          contentStyle: { backgroundColor: "#0d0020" },
        }}
      >
        <Stack.Screen
          name="BirthDetails"
          component={BirthDetailsScreen}
          options={{ title: "VedJyot ✦" }}
        />
        <Stack.Screen
          name="Chat"
          component={ChatScreen}
          options={{ title: "VedJyot — Your Reading ✦" }}
        />
      </Stack.Navigator>
    </NavigationContainer>
  );
}
