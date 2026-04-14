import { createSlice } from "@reduxjs/toolkit";
import storage from "../../utils/storage";

export type Theme = "light" | "dark";

type UiState = {
  theme: Theme;
};

const initialState: UiState = {
  theme: storage.get<Theme>("ui-theme", "dark"),
};

const uiSlice = createSlice({
  name: "ui",
  initialState,
  reducers: {
    setTheme(state, action: { payload: Theme }) {
      state.theme = action.payload;
      storage.set("ui-theme", action.payload);
    },
    toggleTheme(state) {
      state.theme = state.theme === "dark" ? "light" : "dark";
      storage.set("ui-theme", state.theme);
    },
  },
});

export const { setTheme, toggleTheme } = uiSlice.actions;
export default uiSlice.reducer;
