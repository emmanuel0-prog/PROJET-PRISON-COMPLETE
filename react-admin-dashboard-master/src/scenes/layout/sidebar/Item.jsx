/* eslint-disable react/prop-types */
import { MenuItem } from "react-pro-sidebar";
import { useTheme } from "@mui/material";
import { Link, useLocation } from "react-router-dom";

const Item = ({ title, path, icon }) => {
  const location = useLocation();
  const theme = useTheme();
  const isDark = theme.palette.mode === "dark";
  const active = path === location.pathname;
  return (
    <MenuItem
      component={<Link to={path} />}
      to={path}
      icon={icon}
      rootStyles={{
        margin: "2px 10px",
        borderRadius: "8px",
        fontSize: "12.5px",
        fontWeight: active ? 850 : 650,
        color: active ? (isDark ? "#FFFFFF" : "#003366") : theme.palette.text.secondary,
        backgroundColor: active ? (isDark ? "#22344A" : "#EAF2F9") : "transparent",
        borderLeft: active ? "3px solid #D4AF37" : "3px solid transparent",
        "& .pro-icon-wrapper": {
          color: active ? "#D4AF37" : theme.palette.text.secondary,
          marginRight: "8px",
        },
        "&:hover": {
          backgroundColor: active ? (isDark ? "#22344A" : "#EAF2F9") : (isDark ? "#1D2C40" : "#F5F8FB"),
          color: isDark ? "#FFFFFF" : "#003366",
        },
      }}
    >
      {title}
    </MenuItem>
  );
};

export default Item;
