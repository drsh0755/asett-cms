import { TextField } from "@cmsgov/design-system";
import { validateEmail, validatePhone, formatPhoneInput } from "./validation.js";

const DEFAULTS = {
  legend: "Contact Information",
  email: { label: "Email address" },
  contact_phone: {
    label: "Daytime phone",
    hint: "Format: (123) 456-7890.",
  },
  cell_phone: { label: "Cell phone" },
};

function pick(override, key) {
  if (override == null) return DEFAULTS[key];
  if (typeof override === "string") return { label: override };
  return { ...DEFAULTS[key], ...override };
}

const req = (label, isReq) =>
  isReq ? (
    <>
      {label}{" "}
      <span aria-hidden="true" style={{ color: "#cd2026" }}>
        *
      </span>
    </>
  ) : (
    label
  );

export default function ContactFields({
  value,
  onPatch,
  idPrefix = "",
  legend = DEFAULTS.legend,
  labels = {},
  emailReadOnly = false,
  emailHint,
  required = { email: true, contact_phone: true },
}) {
  const emailError = validateEmail(value.email);
  const contactPhoneError = validatePhone(value.contact_phone);
  const cellPhoneError = validatePhone(value.cell_phone);

  const lbl = {
    email: pick(labels.email, "email"),
    contact_phone: pick(labels.contact_phone, "contact_phone"),
    cell_phone: pick(labels.cell_phone, "cell_phone"),
  };

  return (
    <fieldset className="ds-c-fieldset ds-u-margin-bottom--4">
      <legend className="ds-h3 ds-u-margin-bottom--2">{legend}</legend>

      <TextField
        name={`${idPrefix}email`}
        label={req(lbl.email.label, required.email)}
        type="email"
        hint={emailHint || lbl.email.hint}
        value={value.email || ""}
        onChange={(e) => onPatch({ email: e.target.value })}
        errorMessage={emailError || undefined}
        autoComplete="email"
        disabled={emailReadOnly}
      />

      <TextField
        name={`${idPrefix}contact_phone`}
        label={req(lbl.contact_phone.label, required.contact_phone)}
        hint={lbl.contact_phone.hint}
        value={value.contact_phone || ""}
        onChange={(e) =>
          onPatch({ contact_phone: formatPhoneInput(e.target.value) })
        }
        errorMessage={contactPhoneError || undefined}
        inputMode="tel"
        autoComplete="tel"
        className="ds-u-margin-top--3"
      />

      <TextField
        name={`${idPrefix}cell_phone`}
        label={lbl.cell_phone.label}
        hint={lbl.cell_phone.hint}
        value={value.cell_phone || ""}
        onChange={(e) =>
          onPatch({ cell_phone: formatPhoneInput(e.target.value) })
        }
        errorMessage={cellPhoneError || undefined}
        inputMode="tel"
        autoComplete="tel"
        className="ds-u-margin-top--3"
      />
    </fieldset>
  );
}
