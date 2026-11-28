import { createSlice } from "@reduxjs/toolkit";

const initialState = {
  filings: [],
  loading: false,
  error: null,
};

const filingSlice = createSlice({
  name: "filings",
  initialState,

  reducers: {
    setFilings: (state, action) => {
      state.filings = action.payload;
    },

    addFiling: (state, action) => {
      const newFiling = action.payload;

      const exists = state.filings.some(
        (filing) => filing.id === newFiling.id
      );

      if (exists) {
        state.filings = state.filings.map((filing) =>
          filing.id === newFiling.id ? newFiling : filing
        );
      } else {
        state.filings.unshift(newFiling);
      }
    },

    updateFiling: (state, action) => {
      const updatedFiling = action.payload;

      const index = state.filings.findIndex(
        (filing) => filing.id === updatedFiling.id
      );

      if (index !== -1) {
        state.filings[index] = {
          ...state.filings[index],
          ...updatedFiling,
        };
      }
    },

    setLoading: (state, action) => {
      state.loading = action.payload;
    },

    setError: (state, action) => {
      state.error = action.payload;
    },
  },
});

export const {
  setFilings,
  addFiling,
  updateFiling,
  setLoading,
  setError,
} = filingSlice.actions;

export default filingSlice.reducer;