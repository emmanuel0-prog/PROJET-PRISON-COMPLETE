import { useContext, useEffect, useState } from "react";
import {
  AppBar,
  Avatar,
  Badge,
  Box,
  Chip,
  Divider,
  IconButton,
  InputBase,
  Menu,
  MenuItem,
  Stack,
  Toolbar,
  Tooltip,
  Typography,
  useMediaQuery,
  useTheme,
} from "@mui/material";
import {
  DarkModeOutlined,
  LightModeOutlined,
  MenuOutlined,
  NotificationsOutlined,
  PersonOutlined,
  SearchOutlined,
  SettingsOutlined,
  ApartmentOutlined,
  LogoutOutlined,
} from "@mui/icons-material";
import { ColorModeContext } from "../../../theme";
import { ToggledContext } from "../../../App";
import { useLocation } from "react-router-dom";

const Navbar = () => {
  const theme = useTheme();
  const colorMode = useContext(ColorModeContext);
  const { toggled, setToggled } = useContext(ToggledContext);
  const isMobile = useMediaQuery("(max-width:768px)");
  const [user, setUser] = useState({ username: "Utilisateur", role: "Agent" });
  const [profileMenu, setProfileMenu] = useState(null);
  const location = useLocation();
  const pageTitles = {
    "/": "Tableau de bord",
    "/detenus": "Gestion des détenus",
    "/personnel": "Gestion du personnel",
    "/visiteurs": "Gestion des visiteurs",
    "/carcerale": "Vie carcérale",
    "/prisons": "Établissements pénitentiaires",
    "/stocks": "Logistique et stocks",
    "/audit-logs": "Inspection générale",
    "/auth-audit": "Sécurité des connexions",
    "/rapport-ia-ministre": "Rapports institutionnels",
  };
  const currentTitle = Object.entries(pageTitles).find(([path]) =>
    path === "/" ? location.pathname === "/" : location.pathname.startsWith(path)
  )?.[1] || "Administration";
  const establishmentLabel = ["MINISTRE", "INSPECTEUR"].includes(
    String(user.role || "").toUpperCase()
  )
    ? "Couverture nationale"
    : user.etablissement?.nom || "Affectation non configurée";

  useEffect(() => {
    try {
      setUser(JSON.parse(localStorage.getItem("user")) || user);
    } catch {
      // keep safe default
    }
  }, []);

  const logout = () => {
    localStorage.clear();
    window.location.href = "/login";
  };

  return (
    <AppBar
      position="static"
      elevation={0}
      sx={{
        bgcolor: "background.paper",
        color: "text.primary",
        borderBottom: "1px solid",
        borderColor: "divider",
        height: 68,
      }}
    >
      <Toolbar sx={{ minHeight: "68px !important", px: { xs: 1.5, md: 2.5 }, gap: 1.5 }}>
        {isMobile && (
          <IconButton onClick={() => setToggled(!toggled)} aria-label="Ouvrir le menu">
            <MenuOutlined />
          </IconButton>
        )}

        <Box
          sx={{
            display: { xs: "none", sm: "flex" },
            alignItems: "center",
            height: 40,
            minWidth: { sm: 220, md: 300 },
            px: 1,
            border: "1px solid",
            borderColor: "divider",
            borderRadius: "9px",
            bgcolor: theme.palette.mode === "light" ? "#F8FAFC" : "background.default",
          }}
        >
          <SearchOutlined sx={{ ml: 0.5, mr: 1, color: "text.secondary", fontSize: 19 }} />
          <InputBase placeholder="Rechercher dans l’application…" sx={{ flex: 1, fontSize: 13 }} />
          <Chip label="⌘ K" size="small" sx={{ height: 24, bgcolor: "action.hover", fontSize: 10 }} />
        </Box>

        <Box flex={1} />

        <Typography
          sx={{
            display: { xs: "none", lg: "block" },
            position: "absolute",
            left: "50%",
            transform: "translateX(-50%)",
            fontSize: 12,
            fontWeight: 850,
            letterSpacing: ".055em",
            textTransform: "uppercase",
            color: "text.secondary",
          }}
        >
          {currentTitle}
        </Typography>

        <Stack direction="row" alignItems="center" spacing={0.25}>
          <Box sx={{ display: { xs: "none", md: "block" }, mr: 1, textAlign: "right" }}>
            <Typography fontSize={12} color="text.secondary" lineHeight={1.1}>
              Établissement actif
            </Typography>
            <Chip
              icon={<ApartmentOutlined sx={{ fontSize: "14px !important" }} />}
              label={establishmentLabel}
              size="small"
              sx={{
                mt: 0.5,
                bgcolor: theme.palette.mode === "dark" ? "action.selected" : "#EDF4FB",
                color: "primary.main",
                height: 24,
                maxWidth: 250,
                "& .MuiChip-label": { overflow: "hidden", textOverflow: "ellipsis" },
              }}
            />
          </Box>

          <Tooltip title={theme.palette.mode === "dark" ? "Mode clair" : "Mode sombre"}>
            <IconButton onClick={colorMode.toggleColorMode}>
              {theme.palette.mode === "dark" ? <LightModeOutlined /> : <DarkModeOutlined />}
            </IconButton>
          </Tooltip>
          <Tooltip title="Notifications">
            <IconButton>
              <Badge color="error" variant="dot">
                <NotificationsOutlined />
              </Badge>
            </IconButton>
          </Tooltip>

          <Divider orientation="vertical" flexItem sx={{ mx: 1, height: 28, alignSelf: "center" }} />
          <IconButton onClick={(event) => setProfileMenu(event.currentTarget)} sx={{ p: 0.35 }}>
            <Avatar sx={{ width: 38, height: 38, bgcolor: "#003366", fontSize: 14, fontWeight: 850 }}>
              {(user.username || "U").slice(0, 2).toUpperCase()}
            </Avatar>
          </IconButton>
        </Stack>

        <Menu
          anchorEl={profileMenu}
          open={Boolean(profileMenu)}
          onClose={() => setProfileMenu(null)}
          anchorOrigin={{ vertical: "bottom", horizontal: "right" }}
          transformOrigin={{ vertical: "top", horizontal: "right" }}
          PaperProps={{ sx: { width: 230, mt: 1, borderRadius: 3, border: "1px solid", borderColor: "divider" } }}
        >
          <Box px={2} py={1.25}>
            <Typography fontWeight={850} fontSize={14}>{user.username}</Typography>
            <Typography variant="caption" color="text.secondary" sx={{ textTransform: "uppercase" }}>{user.role}</Typography>
          </Box>
          <Divider />
          <MenuItem onClick={() => setProfileMenu(null)}><PersonOutlined sx={{ mr: 1.25, fontSize: 20 }} />Mon profil</MenuItem>
          <MenuItem onClick={() => setProfileMenu(null)}><SettingsOutlined sx={{ mr: 1.25, fontSize: 20 }} />Préférences</MenuItem>
          <Divider />
          <MenuItem onClick={logout} sx={{ color: "error.main" }}><LogoutOutlined sx={{ mr: 1.25, fontSize: 20 }} />Se déconnecter</MenuItem>
        </Menu>
      </Toolbar>
    </AppBar>
  );
};

export default Navbar;
