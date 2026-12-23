import { Box, Breadcrumbs, Link, Typography, Stack, Chip, alpha } from "@mui/material";
import { NavigateNextRounded } from "@mui/icons-material";
import { Link as RouterLink, useLocation } from "react-router-dom";

const labels = {
  detenus: "Gestion des détenus",
  personnel: "Personnel",
  visiteurs: "Visiteurs",
  carcerale: "Vie carcérale",
  prisons: "Établissements",
  tribunaux: "Tribunaux",
  parquets: "Parquets",
  stocks: "Stocks",
  audit: "Audit",
  rapport: "Rapports",
  dashboard: "Tableau de bord",
};

export const GouvPage = ({ title, subtitle, eyebrow, icon, actions, children, maxWidth = 1600 }) => {
  const location = useLocation();
  const segments = location.pathname.split("/").filter(Boolean);
  const section = segments[0] || "dashboard";

  return (
    <Box component="main" sx={{ px: { xs: 2, md: 3, xl: 4 }, py: { xs: 2, md: 3 }, maxWidth, mx: "auto", width: "100%" }}>
      <Stack
        direction={{ xs: "column", lg: "row" }}
        alignItems={{ xs: "stretch", lg: "center" }}
        justifyContent="space-between"
        spacing={2}
        mb={3}
      >
        <Box>
          <Breadcrumbs
            separator={<NavigateNextRounded sx={{ fontSize: 14 }} />}
            sx={{ mb: 1, color: "text.secondary", "& .MuiBreadcrumbs-li": { fontSize: 12 } }}
          >
            <Link component={RouterLink} underline="none" color="inherit" to="/">
              Accueil
            </Link>
            {segments.length > 0 && (
              <Typography color="text.secondary" fontSize={12}>
                {labels[section] || "Administration"}
              </Typography>
            )}
          </Breadcrumbs>
          <Stack direction="row" alignItems="center" spacing={1.5}>
            {icon && (
              <Box
                sx={{
                  width: 44,
                  height: 44,
                  display: "grid",
                  placeItems: "center",
                  borderRadius: "12px",
                  color: "primary.main",
                  bgcolor: (theme) => alpha(theme.palette.primary.main, 0.08),
                  border: "1px solid",
                  borderColor: (theme) => alpha(theme.palette.primary.main, 0.14),
                }}
              >
                {icon}
              </Box>
            )}
            <Box>
              {eyebrow && (
                <Typography variant="caption" sx={{ color: "text.secondary", fontWeight: 800, letterSpacing: ".08em", textTransform: "uppercase" }}>
                  {eyebrow}
                </Typography>
              )}
              <Typography variant="h4" sx={{ fontWeight: 850, color: "text.primary", lineHeight: 1.12 }}>
                {title}
              </Typography>
            </Box>
          </Stack>
          {subtitle && (
            <Typography variant="body2" color="text.secondary" sx={{ mt: 1, ml: icon ? 7.5 : 0 }}>
              {subtitle}
            </Typography>
          )}
        </Box>
        {actions && (
          <Stack direction="row" spacing={1} justifyContent={{ xs: "flex-start", lg: "flex-end" }} flexWrap="wrap">
            {actions}
          </Stack>
        )}
      </Stack>
      {children}
    </Box>
  );
};

export const GouvCard = ({ title, subtitle, action, children, sx = {}, ...props }) => (
  <Box
    component="section"
    sx={{
      bgcolor: "background.paper",
      border: "1px solid",
      borderColor: "divider",
      borderRadius: "14px",
      boxShadow: "0 10px 30px rgba(21,38,60,.055)",
      overflow: "hidden",
      ...sx,
    }}
    {...props}
  >
    {(title || action) && (
      <Stack direction="row" justifyContent="space-between" alignItems="center" px={2.5} py={2} borderBottom="1px solid" borderColor="divider">
        <Box>
          {title && <Typography fontWeight={850}>{title}</Typography>}
          {subtitle && <Typography variant="caption" color="text.secondary" sx={{ mt: 0.25, display: "block" }}>{subtitle}</Typography>}
        </Box>
        {action}
      </Stack>
    )}
    {children}
  </Box>
);

export const GouvStatus = ({ label, tone = "info" }) => {
  const colors = {
    success: ["#EAF7F0", "#217A53"],
    warning: ["#FFF7DD", "#7A5C00"],
    error: ["#FDECEF", "#A62A3A"],
    info: ["#EDF4FB", "#0055A4"],
  };
  const [bg, color] = colors[tone] || colors.info;
  return <Chip label={label} size="small" sx={{ bgcolor: bg, color, border: `1px solid ${alpha(color, 0.16)}`, fontWeight: 850 }} />;
};
