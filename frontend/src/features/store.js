import { configureStore } from "@reduxjs/toolkit";
import filingReducer from "./fillingStore";

export const store = configureStore({
  reducer: {
    filings: filingReducer,
  },
});