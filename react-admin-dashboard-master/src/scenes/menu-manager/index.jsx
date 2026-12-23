import React, { useState, useEffect } from "react";
import {
  Box, Typography, Button, IconButton, useTheme, Dialog, DialogTitle,
  DialogContent, DialogActions, TextField, Select, MenuItem as SelectItem,
  FormControl, InputLabel, Chip, Switch, Tooltip, Accordion, AccordionSummary,
  AccordionDetails, Table, TableBody, TableCell, TableHead, TableRow, Paper
} from "@mui/material";
import {
  Add, Edit, Delete, ExpandMore, DashboardOutlined, PeopleAltOutlined,
  PersonOutlined, EventNoteOutlined, ContactsOutlined, WarningAmber,
  ExitToAppOutlined, MapOutlined, ReceiptOutlined, GavelOutlined,
  SwapHorizOutlined, DirectionsWalkOutlined, EventBusyOutlined,
  CheckCircleOutline, TimelineOutlined, HelpOutlineOutlined, DonutLargeOutlined,
  DescriptionOutlined, MedicalServicesOutlined, InsightsOutlined,
  CalendarTodayOutlined, BadgeOutlined, ListAltOutlined, LocalHospitalOutlined,
  MedicationOutlined, StorefrontOutlined, ShoppingCartOutlined, InventoryOutlined,
  SecurityOutlined, AccountBalance, Gavel, SettingsOutlined, BuildOutlined,
  PublicOutlined, LocationCityOutlined, AccountBalanceOutlined, ApartmentOutlined,
  MeetingRoomOutlined, BarChartOutlined, WavesOutlined, DeleteOutlineOutlined
} from "@mui/icons-material";
import { tokens } from "../../theme"; // ⚠️ Ajuste le chemin selon ton projet
import api from "../../api"; // ⚠️ Fichier Axios centralisé

// 🎨 Liste des rôles système disponibles
const ROLES_AVAILABLE = [
  "ADMIN", "DIRECTEUR", "AGENT", "SECURITE", "MEDECIN", "MINISTRE", "INTENDANT"
];

// 🎨 Dictionnaire d'icônes pour la prévisualisation
const ICON_MAP = {
  DashboardOutlined: <DashboardOutlined />, PeopleAltOutlined: <PeopleAltOutlined />,
  PersonOutlined: <PersonOutlined />, EventNoteOutlined: <EventNoteOutlined />,
  ContactsOutlined: <ContactsOutlined />, WarningAmber: <WarningAmber />,
  ExitToAppOutlined: <ExitToAppOutlined />, MapOutlined: <MapOutlined />,
  ReceiptOutlined: <ReceiptOutlined />, GavelOutlined: <GavelOutlined />,
  SwapHorizOutlined: <SwapHorizOutlined />, DirectionsWalkOutlined: <DirectionsWalkOutlined />,
  EventBusyOutlined: <EventBusyOutlined />, CheckCircleOutline: <CheckCircleOutline />,
  TimelineOutlined: <TimelineOutlined />, HelpOutlineOutlined: <HelpOutlineOutlined />,
  DonutLargeOutlined: <DonutLargeOutlined />, DescriptionOutlined: <DescriptionOutlined />,
  MedicalServicesOutlined: <MedicalServicesOutlined />, InsightsOutlined: <InsightsOutlined />,
  CalendarTodayOutlined: <CalendarTodayOutlined />, BadgeOutlined: <BadgeOutlined />,
  ListAltOutlined: <ListAltOutlined />, LocalHospitalOutlined: <LocalHospitalOutlined />,
  MedicationOutlined: <MedicationOutlined />, StorefrontOutlined: <StorefrontOutlined />,
  ShoppingCartOutlined: <ShoppingCartOutlined />, InventoryOutlined: <InventoryOutlined />,
  SecurityOutlined: <SecurityOutlined />, AccountBalance: <AccountBalance />,
  Gavel: <Gavel />, SettingsOutlined: <SettingsOutlined />, BuildOutlined: <BuildOutlined />,
  PublicOutlined: <PublicOutlined />, LocationCityOutlined: <LocationCityOutlined />,
  AccountBalanceOutlined: <AccountBalanceOutlined />, ApartmentOutlined: <ApartmentOutlined />,
  MeetingRoomOutlined: <MeetingRoomOutlined />, BarChartOutlined: <BarChartOutlined />,
  WavesOutlined: <WavesOutlined />, DeleteOutlineOutlined: <DeleteOutlineOutlined />
};
const ICON_NAMES = Object.keys(ICON_MAP);

const MenuManager = () => {
  const theme = useTheme();
  const colors = tokens(theme.palette.mode);

  const [menuData, setMenuData] = useState([]);
  const [loading, setLoading] = useState(true);

  // États pour les modales
  const [openSectionModal, setOpenSectionModal] = useState(false);
  const [openItemModal, setOpenItemModal] = useState(false);

  // Formulaires
  const [currentSection, setCurrentSection] = useState({ id: null, title: "", order: 1, is_active: true });
  const [currentItem, setCurrentItem] = useState({ id: null, section_id: "", title: "", path: "", icon: "DashboardOutlined", order: 1, is_active: true, roles: [] });

  // Récupérer les données
  const fetchMenuManagementData = async () => {
    try {
      // ⚠️ Assure-toi d'avoir une route API qui renvoie TOUT le menu avec les rôles (sans filtrage utilisateur) pour l'admin
      const response = await api.get("admin/menu-management/");
      setMenuData(response.data);
    } catch (error) {
      console.error("Erreur de récupération :", error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMenuManagementData();
  }, []);

  // --- ACTIONS SECTIONS ---
  const handleSaveSection = async () => {
    try {
      if (currentSection.id) {
        await api.put(`admin/menu-sections/${currentSection.id}/`, currentSection);
      } else {
        await api.post(`admin/menu-sections/`, currentSection);
      }
      setOpenSectionModal(false);
      fetchMenuManagementData();
    } catch (error) {
      console.error("Erreur de sauvegarde section", error);
    }
  };

  const handleDeleteSection = async (id) => {
    if (window.confirm("Supprimer cette section supprimera aussi tous ses sous-menus. Confirmer ?")) {
      await api.delete(`admin/menu-sections/${id}/`);
      fetchMenuManagementData();
    }
  };

  // --- ACTIONS ITEMS ---
  const handleSaveItem = async () => {
    try {
      if (currentItem.id) {
        await api.put(`admin/menu-items/${currentItem.id}/`, currentItem);
      } else {
        await api.post(`admin/menu-items/`, currentItem);
      }
      setOpenItemModal(false);
      fetchMenuManagementData();
    } catch (error) {
      console.error("Erreur de sauvegarde item", error);
    }
  };

  const handleDeleteItem = async (id) => {
    if (window.confirm("Confirmer la suppression de ce menu ?")) {
      await api.delete(`admin/menu-items/${id}/`);
      fetchMenuManagementData();
    }
  };

  return (
    <Box m="20px">
      {/* HEADER */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb="30px">
        <Box>
          <Typography variant="h3" fontWeight="bold" color={colors.gray[100]}>
            Gestion du Menu Dynamique
          </Typography>
          <Typography variant="subtitle1" color={colors.greenAccent[400]}>
            Configurez les sections, les liens et les permissions d'accès.
          </Typography>
        </Box>
        <Button
          variant="contained"
          color="secondary"
          startIcon={<Add />}
          onClick={() => { setCurrentSection({ id: null, title: "", order: 1, is_active: true }); setOpenSectionModal(true); }}
          sx={{ fontWeight: "bold", padding: "10px 20px" }}
        >
          Nouvelle Section
        </Button>
      </Box>

      {/* CONTENU (ACCORDÉONS) */}
      <Box>
        {menuData.map((section) => (
          <Accordion key={section.id} sx={{ backgroundColor: colors.primary[400], mb: "10px", borderRadius: "8px !important" }}>
            <AccordionSummary expandIcon={<ExpandMore />}>
              <Box display="flex" justifyContent="space-between" alignItems="center" width="100%" mr={2}>
                <Box display="flex" alignItems="center" gap={2}>
                  <Typography variant="h5" fontWeight="bold" color={colors.greenAccent[500]}>
                    {section.title}
                  </Typography>
                  <Chip label={`Ordre: ${section.order}`} size="small" sx={{ backgroundColor: colors.primary[500] }} />
                  {!section.is_active && <Chip label="Inactif" size="small" color="error" />}
                </Box>
                <Box>
                  <Tooltip title="Ajouter un sous-menu">
                    <IconButton size="small" onClick={(e) => {
                      e.stopPropagation();
                      setCurrentItem({ id: null, section_id: section.id, title: "", path: "/", icon: "DashboardOutlined", order: 1, is_active: true, roles: [] });
                      setOpenItemModal(true);
                    }}>
                      <Add sx={{ color: colors.blueAccent[400] }} />
                    </IconButton>
                  </Tooltip>
                  <Tooltip title="Modifier la section">
                    <IconButton size="small" onClick={(e) => { e.stopPropagation(); setCurrentSection(section); setOpenSectionModal(true); }}>
                      <Edit sx={{ color: colors.greenAccent[400] }} />
                    </IconButton>
                  </Tooltip>
                  <Tooltip title="Supprimer la section">
                    <IconButton size="small" onClick={(e) => { e.stopPropagation(); handleDeleteSection(section.id); }}>
                      <Delete sx={{ color: colors.redAccent[500] }} />
                    </IconButton>
                  </Tooltip>
                </Box>
              </Box>
            </AccordionSummary>

            <AccordionDetails>
              <Table component={Paper} sx={{ backgroundColor: colors.primary[500], backgroundImage: "none" }}>
                <TableHead>
                  <TableRow>
                    <TableCell><strong>Icône</strong></TableCell>
                    <TableCell><strong>Titre</strong></TableCell>
                    <TableCell><strong>Chemin (URL)</strong></TableCell>
                    <TableCell><strong>Rôles Autorisés</strong></TableCell>
                    <TableCell align="right"><strong>Actions</strong></TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {section.items?.map((item) => (
                    <TableRow key={item.id} hover>
                      <TableCell>{ICON_MAP[item.icon]}</TableCell>
                      <TableCell>{item.title}</TableCell>
                      <TableCell>{item.path}</TableCell>
                      <TableCell>
                        <Box display="flex" gap={1} flexWrap="wrap">
                          {item.roles.map((role) => (
                            <Chip key={role} label={role} size="small" sx={{ backgroundColor: colors.blueAccent[700] }} />
                          ))}
                        </Box>
                      </TableCell>
                      <TableCell align="right">
                        <IconButton size="small" onClick={() => { setCurrentItem({ ...item, section_id: section.id }); setOpenItemModal(true); }}>
                          <Edit fontSize="small" sx={{ color: colors.greenAccent[400] }} />
                        </IconButton>
                        <IconButton size="small" onClick={() => handleDeleteItem(item.id)}>
                          <Delete fontSize="small" sx={{ color: colors.redAccent[500] }} />
                        </IconButton>
                      </TableCell>
                    </TableRow>
                  ))}
                  {(!section.items || section.items.length === 0) && (
                    <TableRow><TableCell colSpan={5} align="center">Aucun élément dans cette section.</TableCell></TableRow>
                  )}
                </TableBody>
              </Table>
            </AccordionDetails>
          </Accordion>
        ))}
      </Box>

      {/* MODALE SECTION */}
      <Dialog open={openSectionModal} onClose={() => setOpenSectionModal(false)} maxWidth="sm" fullWidth>
        <DialogTitle>{currentSection.id ? "Modifier la Section" : "Nouvelle Section"}</DialogTitle>
        <DialogContent dividers>
          <TextField fullWidth margin="dense" label="Titre de la section" variant="outlined" value={currentSection.title} onChange={(e) => setCurrentSection({ ...currentSection, title: e.target.value })} />
          <TextField fullWidth margin="dense" label="Ordre d'affichage" type="number" variant="outlined" value={currentSection.order} onChange={(e) => setCurrentSection({ ...currentSection, order: e.target.value })} />
          <Box mt={2}>
            <Typography component="span" mr={2}>Actif :</Typography>
            <Switch checked={currentSection.is_active} onChange={(e) => setCurrentSection({ ...currentSection, is_active: e.target.checked })} color="secondary" />
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpenSectionModal(false)} color="inherit">Annuler</Button>
          <Button onClick={handleSaveSection} variant="contained" color="secondary">Enregistrer</Button>
        </DialogActions>
      </Dialog>

      {/* MODALE ITEM (SOUS-MENU) */}
      <Dialog open={openItemModal} onClose={() => setOpenItemModal(false)} maxWidth="md" fullWidth>
        <DialogTitle>{currentItem.id ? "Modifier le sous-menu" : "Nouveau sous-menu"}</DialogTitle>
        <DialogContent dividers>
          <Box display="grid" gridTemplateColumns="repeat(2, 1fr)" gap={2}>
            <TextField fullWidth label="Titre" value={currentItem.title} onChange={(e) => setCurrentItem({ ...currentItem, title: e.target.value })} />
            <TextField fullWidth label="Chemin (/url)" value={currentItem.path} onChange={(e) => setCurrentItem({ ...currentItem, path: e.target.value })} />

            {/* Sélection de l'icône avec prévisualisation */}
            <FormControl fullWidth>
              <InputLabel>Icône</InputLabel>
              <Select
                value={currentItem.icon}
                label="Icône"
                onChange={(e) => setCurrentItem({ ...currentItem, icon: e.target.value })}
                renderValue={(selected) => (
                  <Box display="flex" alignItems="center" gap={1}>
                    {ICON_MAP[selected]} {selected}
                  </Box>
                )}
              >
                {ICON_NAMES.map((iconName) => (
                  <SelectItem key={iconName} value={iconName}>
                    <Box display="flex" alignItems="center" gap={2}>
                      {ICON_MAP[iconName]} {iconName}
                    </Box>
                  </SelectItem>
                ))}
              </Select>
            </FormControl>

            <TextField fullWidth label="Ordre" type="number" value={currentItem.order} onChange={(e) => setCurrentItem({ ...currentItem, order: e.target.value })} />

            {/* Multi-sélection des Rôles */}
            <FormControl fullWidth sx={{ gridColumn: "span 2" }}>
              <InputLabel>Rôles Autorisés</InputLabel>
              <Select
                multiple
                value={currentItem.roles}
                onChange={(e) => setCurrentItem({ ...currentItem, roles: e.target.value })}
                renderValue={(selected) => (
                  <Box display="flex" flexWrap="wrap" gap={0.5}>
                    {selected.map((value) => (
                      <Chip key={value} label={value} size="small" />
                    ))}
                  </Box>
                )}
              >
                {ROLES_AVAILABLE.map((role) => (
                  <SelectItem key={role} value={role}>{role}</SelectItem>
                ))}
              </Select>
            </FormControl>
          </Box>
          <Box mt={3}>
            <Typography component="span" mr={2}>Actif :</Typography>
            <Switch checked={currentItem.is_active} onChange={(e) => setCurrentItem({ ...currentItem, is_active: e.target.checked })} color="secondary" />
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpenItemModal(false)} color="inherit">Annuler</Button>
          <Button onClick={handleSaveItem} variant="contained" color="secondary">Enregistrer</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default MenuManager;