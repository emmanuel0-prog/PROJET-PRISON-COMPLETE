/* eslint-disable react/prop-types */
import { Box, Typography, useTheme, alpha } from "@mui/material";
import { tokens } from "../theme";

const Header = ({ title, subtitle }) => {
  const theme = useTheme();
  const colors = tokens(theme.palette.mode);
  return (
    <Box
      mb="26px"
      px={{ xs: 0, md: 0.25 }}
      sx={{
        position: "relative",
        "&::before": {
          content: '""',
          position: "absolute",
          left: 0,
          top: 2,
          width: 4,
          height: 38,
          borderRadius: 2,
          background: "#D4AF37",
        },
      }}
    >
      <Box pl="16px">
      <Typography
        variant="h2"
        fontWeight="850"
        color={colors.gray[100]}
        mb="4px"
        sx={{ fontSize: { xs: 26, md: 32 }, letterSpacing: "-.025em" }}
      >
        {title}
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ maxWidth: 720 }}>
        {subtitle}
      </Typography>
      </Box>
    </Box>
  );
};

export default Header;
