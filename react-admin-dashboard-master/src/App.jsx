import React, { createContext, useState } from "react";
import { Box, Button, CssBaseline, ThemeProvider, Typography } from "@mui/material";
import { ColorModeContext, useMode } from "./theme";
import { Navbar, SideBar } from "./scenes";
import { Outlet } from "react-router-dom";
import { Link as RouterLink, Navigate, useLocation } from "react-router-dom";
import { canAccessPath, getRoleHomePath, getRoleHomeTitle } from "./roleAccess";

export const ToggledContext = createContext(null);

function App() {
  const [theme, colorMode] = useMode();
  const [toggled, setToggled] = useState(false);
  const values = { toggled, setToggled };
  const location = useLocation();
  const currentUser = (() => {
    try {
      return JSON.parse(localStorage.getItem("user") || "{}");
    } catch {
      return {};
    }
  })();
  const role = currentUser.role;
  const isSuperuser = Boolean(currentUser.is_superuser);
  const homePath = getRoleHomePath(role, isSuperuser);
  const isHomeRedirect = location.pathname === "/" && homePath !== "/";
  const hasRouteAccess = canAccessPath(role, location.pathname, isSuperuser);
  const accent = location.pathname.startsWith("/audit") || location.pathname.startsWith("/auth-audit")
    ? "#CE1021"
    : location.pathname.startsWith("/rapport") || location.pathname.startsWith("/dashministre")
      ? "#D4AF37"
      : location.pathname.startsWith("/detenus") || location.pathname.startsWith("/carcerale")
        ? "#0055A4"
        : "#003366";
  
  return (
    <ColorModeContext.Provider value={colorMode}>
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <ToggledContext.Provider value={values}>
          <Box sx={{ display: "flex", height: "100vh", maxWidth: "100%", bgcolor: "background.default" }}>
            <SideBar />
            <Box
              sx={{
                flexGrow: 1,
                display: "flex",
                flexDirection: "column",
                height: "100%",
                maxWidth: "100%",
              }}
            >
              <Navbar />
              <Box
                sx={{
                  overflowY: "auto",
                  flex: 1,
                  maxWidth: "100%",
                  bgcolor: "background.default",
                  position: "relative",
                  "&::before": {
                    content: '""',
                    position: "fixed",
                    top: 68,
                    left: 0,
                    right: 0,
                    height: "3px",
                    zIndex: 1200,
                    background: `linear-gradient(90deg, ${accent} 0 72%, #D4AF37 72% 78%, #CE1021 78% 100%)`,
                  },
                  "& > *": { minHeight: "100%" },
                  "& .MuiPaper-root": {
                    transition: "box-shadow 180ms ease, border-color 180ms ease",
                  },
                  "& .MuiPaper-root:hover": { boxShadow: "0 12px 32px rgba(21,38,60,.08)" },
                }}
              >
                {isHomeRedirect ? (
                  <Navigate to={homePath} replace />
                ) : hasRouteAccess ? (
                  <Outlet />
                ) : (
                  <Box sx={{ maxWidth: 680, mx: "auto", my: 8, p: 4, textAlign: "center" }}>
                    <Typography variant="h4" fontWeight={800} gutterBottom>Accès non autorisé</Typography>
                    <Typography color="text.secondary" sx={{ mb: 3 }}>
                      Cette interface n’est pas attribuée à votre profil ({role || "non défini"}).
                    </Typography>
                    <Button component={RouterLink} to={homePath} variant="contained">Ouvrir {getRoleHomeTitle(role)}</Button>
                  </Box>
                )}
              </Box>
            </Box>
          </Box>
        </ToggledContext.Provider>
      </ThemeProvider>
    </ColorModeContext.Provider>
  );
}

export default App;
