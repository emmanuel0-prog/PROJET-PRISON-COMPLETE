import { createTheme } from "@mui/material";
import { useMemo } from "react";
import { useState } from "react";
import { createContext } from "react";

// Color Design Tokens
export const tokens = (mode) => ({
  ...(mode === "dark"
    ? {
        gray: {
          100: "#e0e0e0",
          200: "#c2c2c2",
          300: "#a3a3a3",
          400: "#858585",
          500: "#666666",
          600: "#525252",
          700: "#3d3d3d",
          800: "#292929",
          900: "#141414",
        },
        primary: {
          100: "#d0d1d5",
          200: "#a1a4ab",
          300: "#727681",
          400: "#434957",
          500: "#141b2d",
          600: "#101624",
          700: "#0c101b",
          800: "#080b12",
          900: "#040509",
        },
        greenAccent: {
          100: "#dbf5ee",
          200: "#b7ebde",
          300: "#94e2cd",
          400: "#70d8bd",
          500: "#4cceac",
          600: "#3da58a",
          700: "#2e7c67",
          800: "#1e5245",
          900: "#0f2922",
        },
        redAccent: {
          100: "#f8dcdb",
          200: "#f1b9b7",
          300: "#e99592",
          400: "#e2726e",
          500: "#db4f4a",
          600: "#af3f3b",
          700: "#832f2c",
          800: "#58201e",
          900: "#2c100f",
        },
        blueAccent: {
          100: "#DCE9F5",
          200: "#B9D2EB",
          300: "#8DB5DC",
          400: "#5B91C4",
          500: "#0055A4",
          600: "#004887",
          700: "#003366",
          800: "#00264D",
          900: "#001A33",
        },
      }
    : {
        gray: {
          100: "#141414",
          200: "#292929",
          300: "#3d3d3d",
          400: "#525252",
          500: "#666666",
          600: "#858585",
          700: "#a3a3a3",
          800: "#c2c2c2",
          900: "#e0e0e0",
        },
        primary: {
          100: "#040509",
          200: "#080b12",
          300: "#0c101b",
          400: "#fcfcfc",
          500: "#f2f0f0",
          600: "#434957",
          700: "#727681",
          800: "#a1a4ab",
          900: "#d0d1d5",
        },
        greenAccent: {
          100: "#0f2922",
          200: "#1e5245",
          300: "#2e7c67",
          400: "#3da58a",
          500: "#4cceac",
          600: "#70d8bd",
          700: "#94e2cd",
          800: "#b7ebde",
          900: "#dbf5ee",
        },
        redAccent: {
          100: "#2c100f",
          200: "#58201e",
          300: "#832f2c",
          400: "#af3f3b",
          500: "#db4f4a",
          600: "#e2726e",
          700: "#e99592",
          800: "#f1b9b7",
          900: "#f8dcdb",
        },
        blueAccent: {
          100: "#DCE9F5",
          200: "#B9D2EB",
          300: "#8DB5DC",
          400: "#5B91C4",
          500: "#0055A4",
          600: "#004887",
          700: "#003366",
          800: "#00264D",
          900: "#001A33",
        },
      }),
});

// Mui Theme Settings
export const themeSettings = (mode) => {
  const colors = tokens(mode);

  return {
    palette: {
      mode: mode,
      ...(mode === "dark"
        ? {
            primary: { main: "#0055A4" },
            secondary: { main: "#F7D117" },
            error: { main: "#CE1021" },
            neutral: {
              dark: colors.gray[700],
              main: colors.gray[500],
              light: colors.gray[100],
            },
            background: {
              default: "#101A28",
              paper: "#182536",
            },
          }
        : {
            primary: { main: "#003366" },
            secondary: { main: "#D4AF37" },
            error: { main: "#CE1021" },
            neutral: {
              dark: colors.gray[700],
              main: colors.gray[500],
              light: colors.gray[100],
            },
            background: {
              default: "#F8FAFC",
              paper: "#FFFFFF",
            },
          }),
    },
    typography: {
      fontFamily: ["Source Sans 3", "Inter", "sans-serif"].join(","),
      fontSize: 13,
      button: { fontWeight: 700, textTransform: "none", letterSpacing: ".01em" },
      h1: {
        fontFamily: ["Source Sans Pro", "sans-serif"].join(","),
        fontSize: 40,
      },
      h2: {
        fontFamily: ["Source Sans Pro", "sans-serif"].join(","),
        fontSize: 32,
      },
      h3: {
        fontFamily: ["Source Sans Pro", "sans-serif"].join(","),
        fontSize: 24,
      },
      h4: {
        fontFamily: ["Source Sans Pro", "sans-serif"].join(","),
        fontSize: 20,
      },
      h5: {
        fontFamily: ["Source Sans Pro", "sans-serif"].join(","),
        fontSize: 16,
      },
      h6: {
        fontFamily: ["Source Sans Pro", "sans-serif"].join(","),
        fontSize: 14,
      },
    },
    shape: { borderRadius: 12 },
    components: {
      MuiCssBaseline: {
        styleOverrides: {
          body: {
            margin: 0,
            backgroundColor: mode === "light" ? "#F8FAFC" : "#101A28",
            color: mode === "light" ? "#1E293B" : "#E6EDF5",
            "--gouv-page": mode === "light" ? "#F8FAFC" : "#101A28",
            "--gouv-surface": mode === "light" ? "#FFFFFF" : "#182536",
            "--gouv-surface-muted": mode === "light" ? "#FBFCFE" : "#1D2C40",
            "--gouv-text": mode === "light" ? "#26374A" : "#E6EDF5",
            "--gouv-border": mode === "light" ? "#E6ECF3" : "#2A3A50",
            "--gouv-table-header": mode === "light" ? "#F4F7FB" : "#22344A",
            "--gouv-row-hover": mode === "light" ? "#F7FAFF" : "#203249",
          },
          "::selection": {
            background: "#0055A4",
            color: "#FFFFFF",
          },
        },
      },
      MuiPaper: {
        styleOverrides: {
          root: {
            backgroundImage: "none",
            borderColor: mode === "light" ? "#E6ECF3" : "#2A3A50",
          },
        },
      },
      MuiButton: {
        defaultProps: { disableElevation: true },
        styleOverrides: {
          root: {
            minHeight: 40,
            borderRadius: 9,
            paddingInline: 16,
            fontWeight: 800,
          },
          containedPrimary: {
            backgroundImage: "linear-gradient(135deg, #003366 0%, #0055A4 100%)",
            boxShadow: "0 8px 18px rgba(0,51,102,.14)",
          },
        },
      },
      MuiTextField: {
        defaultProps: { size: "small" },
      },
      MuiOutlinedInput: {
        styleOverrides: {
          root: {
            borderRadius: 9,
            backgroundColor: mode === "light" ? "#FFFFFF" : "#182536",
          },
        },
      },
      MuiCard: {
        styleOverrides: {
          root: {
            border: `1px solid ${mode === "light" ? "#E6ECF3" : "#2A3A50"}`,
            borderRadius: 12,
          },
        },
      },
      MuiChip: {
        styleOverrides: {
          root: { borderRadius: 7, fontWeight: 800 },
        },
      },
      MuiTooltip: {
        styleOverrides: {
          tooltip: { borderRadius: 8, fontSize: 12, padding: "8px 10px" },
        },
      },
      MuiDialog: {
        styleOverrides: {
          paper: { borderRadius: 16 },
        },
      },
    },
  };
};

// Context For Color Mode
export const ColorModeContext = createContext({
  toggleColorMode: () => {},
});

export const useMode = () => {
  const [mode, setMode] = useState("light");

  const colorMode = useMemo(() => ({
    toggleColorMode: () =>
      setMode((prev) => (prev === "light" ? "dark" : "light")),
  }));

  const theme = useMemo(() => createTheme(themeSettings(mode), [mode]));

  return [theme, colorMode];
};
