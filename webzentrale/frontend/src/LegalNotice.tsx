import { t } from "./i18n";
import {
  Box,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  IconButton,
  Stack,
  Typography,
} from "@mui/material";
import { Close } from "@mui/icons-material";
import notices from "./legal-notices.json";

export default function LegalNotice({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  return (
    <Dialog
      id="legal-notice"
      open={open}
      onClose={onClose}
      fullWidth
      maxWidth="md"
      scroll="paper"
      aria-labelledby="legal-notice-title"
    >
      <DialogTitle id="legal-notice-title" sx={{ pr: 7 }}>
        {t(" Copyright & Lizenz ")}<IconButton
          aria-label={t("Lizenzhinweise schließen")}
          onClick={onClose}
          sx={{ position: "absolute", right: 12, top: 12 }}
        >
          <Close />
        </IconButton>
      </DialogTitle>
      <DialogContent dividers>
        <Typography variant="caption" color="text.secondary" display="block" mb={2}>{t("Original-Lizenztext (Deutsch)")}</Typography>
        <Typography
          component="div"
          sx={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere", mb: 3 }}
        >
          {notices.copyright}
        </Typography>
        <Divider sx={{ mb: 3 }} />
        <Typography
          component="div"
          variant="body2"
          sx={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere", lineHeight: 1.75 }}
        >
          {notices.license}
        </Typography>
        <Box mt={3}>
          <Typography component="h3" variant="subtitle1" fontWeight={650}>
            {t(" Drittanbieter und Quellen ")}</Typography>
          <Typography variant="body2" color="text.secondary" mt={1}>
            {t(" Für fremde Bestandteile gelten die jeweiligen Lizenzen und Urheberangaben. Diese bleiben von den ELENA-Nutzungsbedingungen unberührt. Die vollständigen Projekthinweise können hier heruntergeladen werden. ")}</Typography>
          <Stack direction="row" flexWrap="wrap" gap={1} mt={1.5}>
            <Button component="a" href="/legal/COPYRIGHT.txt" download>
              {t(" Copyrighthinweis ")}</Button>
            <Button component="a" href="/legal/LICENSE.txt" download>
              {t(" Lizenztext ")}</Button>
            <Button component="a" href="/legal/THIRD_PARTY_NOTICES.md" download>
              {t(" Drittanbieterhinweise ")}</Button>
          </Stack>
        </Box>
      </DialogContent>
      <DialogActions sx={{ px: 3, py: 2 }}>
        <Button onClick={onClose} variant="contained">
          {t(" Schließen ")}</Button>
      </DialogActions>
    </Dialog>
  );
}
