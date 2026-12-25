/* eslint-disable react/prop-types */
import { Avatar, Box, IconButton, Typography, useTheme, Tooltip, CircularProgress } from "@mui/material";
import { useContext, useState, useEffect } from "react";
import { tokens } from "../../../theme";
import { Menu, MenuItem, Sidebar } from "react-pro-sidebar";
import {
  BarChartOutlined, CalendarTodayOutlined, ContactsOutlined, DashboardOutlined,
  DonutLargeOutlined, HelpOutlineOutlined, MapOutlined, MenuOutlined,
  PeopleAltOutlined, PersonOutlined, ReceiptOutlined, TimelineOutlined,
  WavesOutlined, CheckCircleOutline, DeleteOutlineOutlined, WarningAmber,
  InsightsOutlined, DescriptionOutlined, ExitToAppOutlined, SettingsOutlined, 
  BuildOutlined, PublicOutlined, LocationCityOutlined, AccountBalanceOutlined,
  ApartmentOutlined, MeetingRoomOutlined, GavelOutlined,
  SwapHorizOutlined, DirectionsWalkOutlined, EventBusyOutlined, BadgeOutlined, 
  ListAltOutlined, LocalHospitalOutlined, MedicationOutlined, StorefrontOutlined, 
  ShoppingCartOutlined, InventoryOutlined, SecurityOutlined, EventNoteOutlined, 
  ConstructionOutlined, RestaurantOutlined, AccountBalance, Gavel, VerifiedUser,
  MedicalServicesOutlined
} from "@mui/icons-material";
import avatar from "../../../assets/images/avatar.png";
import logo from "../../../assets/images/logo.png";
import drapeauRdc from "../../../assets/rdc.png";
import Item from "./Item";
import { ToggledContext } from "../../../App";
import api from "../../../api"; // 👈 Fichier Axios centralisé
import { canAccessPath, getRoleFallbackMenu } from "../../../roleAccess";

// 🎨 Table de correspondance pour associer le nom du string en BD au composant d'icône React
const ICON_MAP = {
  DashboardOutlined: <DashboardOutlined />,
  VerifiedUser: <VerifiedUser />,
  PeopleAltOutlined: <PeopleAltOutlined />,
  PersonOutlined: <PersonOutlined />,
  EventNoteOutlined: <EventNoteOutlined />,
  ContactsOutlined: <ContactsOutlined />,
  WarningAmber: <WarningAmber />,
  ExitToAppOutlined: <ExitToAppOutlined />,
  MapOutlined: <MapOutlined />,
  ReceiptOutlined: <ReceiptOutlined />,
  GavelOutlined: <GavelOutlined />,
  SwapHorizOutlined: <SwapHorizOutlined />,
  DirectionsWalkOutlined: <DirectionsWalkOutlined />,
  EventBusyOutlined: <EventBusyOutlined />,
  CheckCircleOutline: <CheckCircleOutline />,
  TimelineOutlined: <TimelineOutlined />,
  HelpOutlineOutlined: <HelpOutlineOutlined />,
  DonutLargeOutlined: <DonutLargeOutlined />,
  DescriptionOutlined: <DescriptionOutlined />,
  MedicalServicesOutlined: <MedicalServicesOutlined />,
  InsightsOutlined: <InsightsOutlined />,
  CalendarTodayOutlined: <CalendarTodayOutlined />,
  BadgeOutlined: <BadgeOutlined />,
  ListAltOutlined: <ListAltOutlined />,
  LocalHospitalOutlined: <LocalHospitalOutlined />,
  MedicationOutlined: <MedicationOutlined />,
  StorefrontOutlined: <StorefrontOutlined />,
  ShoppingCartOutlined: <ShoppingCartOutlined />,
  InventoryOutlined: <InventoryOutlined />,
  SecurityOutlined: <SecurityOutlined />,
  AccountBalance: <AccountBalance />,
  Gavel: <Gavel />,
  ConstructionOutlined: <ConstructionOutlined />,
  RestaurantOutlined: <RestaurantOutlined />,
  SettingsOutlined: <SettingsOutlined />,
  BuildOutlined: <BuildOutlined />,
  PublicOutlined: <PublicOutlined />,
  LocationCityOutlined: <LocationCityOutlined />,
  AccountBalanceOutlined: <AccountBalanceOutlined />,
  ApartmentOutlined: <ApartmentOutlined />,
  MeetingRoomOutlined: <MeetingRoomOutlined />,
  BarChartOutlined: <BarChartOutlined />,
  WavesOutlined: <WavesOutlined />,
  DeleteOutlineOutlined: <DeleteOutlineOutlined />
};

const handleLogout = async () => {
  const refreshToken = localStorage.getItem("refresh");
  try {
    if (refreshToken) {
      await api.post("logout/", { refresh: refreshToken });
    }
  } catch (error) {
    console.error("Erreur lors de la déconnexion backend :", error);
  } finally {
    localStorage.clear();
    window.location.href = "/login";
  }
};

const SideBar = () => {
  const [collapsed, setCollapsed] = useState(false);
  const { toggled, setToggled } = useContext(ToggledContext);
  const theme = useTheme();
  const colors = tokens(theme.palette.mode);

  // État local pour les données utilisateur et le menu dynamique
  const [userData, setUserData] = useState({ username: "Déconnecté", role: "Inconnu", is_superuser: false });
  const [menuSections, setMenuSections] = useState([]);
  const [loading, setLoading] = useState(true);
  const isSuperuser = Boolean(userData.is_superuser);
  const visibleSections = menuSections
    .map((section) => ({
      ...section,
      items: (section.items || []).filter((item) =>
        canAccessPath(userData.role, item.path, isSuperuser)
      ),
    }))
    .filter((section) => section.items.length > 0);
  const vigieLink = getRoleFallbackMenu(userData.role, isSuperuser)
    .find((item) => item.path === "/detenus/vigie");
  const sectionsWithVigie = vigieLink && !visibleSections.some(
    (section) => section.items.some((item) => item.path === vigieLink.path)
  )
    ? [...visibleSections, { id: "vigie-procedurale", title: "Garanties procédurales", items: [vigieLink] }]
    : visibleSections;

  useEffect(() => {
    // 1. Chargement de l'utilisateur
    const storedUser = localStorage.getItem("user");
    if (storedUser) {
      setUserData(JSON.parse(storedUser));
    }

    // 2. Chargement dynamique du menu filtré depuis le backend
    const fetchMenu = async () => {
      try {
        const response = await api.get("menu/");
        setMenuSections(response.data);
      } catch (error) {
        console.error("Erreur lors de la récupération du menu dynamique :", error);
      } finally {
        setLoading(false);
      }
    };

    fetchMenu();
  }, []);

  return (
    <Sidebar
      backgroundColor={theme.palette.mode === "dark" ? "#182536" : "#FFFFFF"}
      rootStyles={{
        border: 0,
        height: "100%",
        borderRight: "1px solid",
        borderRightColor: theme.palette.mode === "dark" ? "#2A3A50" : "#E6ECF3",
      }}
      collapsed={collapsed}
      toggled={toggled}
      breakPoint="md"
      onBackdropClick={() => setToggled(false)}
    >
      {/* HEADER LOGO */}
      <Menu menuItemStyles={{ button: { ":hover": { background: "transparent" } } }}>
        <MenuItem
          rootStyles={{
            margin: "6px 0 12px 0",
            paddingInline: "8px",
            color: colors.gray[100],
          }}
        >
          <Box sx={{ display: "flex", alignItems: "center", width: "100%", minWidth: 0, gap: 0.5 }}>
            {!collapsed && (
              <Box sx={{ display: "flex", alignItems: "center", flex: "1 1 0", minWidth: 0, gap: 1 }}>
                <Box
                  component="img"
                  src={drapeauRdc}
                  alt="Drapeau RDC"
                  sx={{ width: 34, height: 34, flexShrink: 0, borderRadius: "8px", objectFit: "cover", boxShadow: "0 4px 12px rgba(0,51,102,.12)" }}
                />
                <Box sx={{ minWidth: 0, flex: 1 }}>
                  <Typography
                    variant="subtitle2"
                    fontWeight={900}
                    color="#003366"
                    sx={{ fontSize: "10px", letterSpacing: ".25px", lineHeight: 1.15, overflowWrap: "anywhere" }}
                  >
                    SERVICES PÉNITENTIAIRES
                  </Typography>
                  <Typography
                    variant="caption"
                    color="text.secondary"
                    sx={{ display: "block", mt: 0.25, fontSize: "8px", fontWeight: 700, lineHeight: 1.2, overflowWrap: "anywhere" }}
                  >
                    République démocratique du Congo
                  </Typography>
                </Box>
              </Box>
            )}
            <IconButton
              size="small"
              onClick={() => setCollapsed(!collapsed)}
              sx={{ flexShrink: 0 }}
              aria-label={collapsed ? "Développer le menu" : "Réduire le menu"}
            >
              <MenuOutlined />
            </IconButton>
          </Box>
        </MenuItem>
      </Menu>

      {/* BOUTON DÉCONNEXION */}
      <Menu>
        <MenuItem
          onClick={async () => {
            if (window.confirm("Voulez-vous vraiment vous déconnecter ?")) {
              await handleLogout();
            }
          }}
          icon={
            <Tooltip title="Déconnexion">
              <ExitToAppOutlined sx={{ color: colors.redAccent[500] }} />
            </Tooltip>
          }
          style={{
            marginTop: "10px",
            color: colors.redAccent[500],
            fontWeight: "bold"
          }}
        >
          {!collapsed && "Déconnexion"}
        </MenuItem>
      </Menu>

      {/* PROFIL UTILISATEUR */}
      {!collapsed && (
        <Box
          mx="16px"
          mb="18px"
          mt="6px"
          px="12px"
          py="12px"
          display="flex"
          alignItems="center"
          gap="10px"
          sx={{
            borderRadius: "12px",
            border: "1px solid",
            borderColor: "divider",
            bgcolor: theme.palette.mode === "dark" ? "#1D2C40" : "#F8FAFC",
          }}
        >
          <Avatar src={avatar} sx={{ width: 42, height: 42, border: "2px solid #FFFFFF", bgcolor: "#003366" }} />
          <Box minWidth={0}>
            <Typography variant="body2" fontWeight={850} color="text.primary" noWrap textTransform="capitalize">
              {userData.username}
            </Typography>
            <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700, textTransform: "uppercase" }}>
              {userData.role}
            </Typography>
          </Box>
        </Box>
      )}

      {/* MENU DYNAMIQUE BASSÉ SUR L'API */}
      <Box mb={5} pl={collapsed ? undefined : "5%"}>
        {loading ? (
          <Box display="flex" justifyContent="center" p={3}>
            <CircularProgress color="secondary" size={30} />
          </Box>
        ) : (
          (sectionsWithVigie.length ? sectionsWithVigie : [{
            title: "Mon espace",
            items: getRoleFallbackMenu(userData.role, isSuperuser)
              .filter((item) => canAccessPath(userData.role, item.path, isSuperuser)),
          }]).map((section) => (
            <Box key={section.id || section.title}>
              <Typography
                variant="caption"
                color="text.secondary"
                sx={{ m: "12px 0 6px 14px", display: "block", fontWeight: 850, letterSpacing: ".075em", textTransform: "uppercase" }}
              >
                {!collapsed ? section.title : " "}
              </Typography>
              <Menu>
                {section.items.map((item) => (
                  <Item
                    key={item.id || item.path}
                    title={item.title}
                    path={item.path}
                    colors={colors}
                    icon={ICON_MAP[item.icon] || <DashboardOutlined />}
                  />
                ))}
              </Menu>
            </Box>
          ))
        )}
      </Box>
    </Sidebar>
  );
};

export default SideBar;