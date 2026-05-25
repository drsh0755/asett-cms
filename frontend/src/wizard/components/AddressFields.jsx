import { TextField, Dropdown } from "@cmsgov/design-system";
import { useLookups } from "../../hooks/useLookups.js";
import { validateZip } from "./validation.js";

// `required` is an object of { field: bool } controlling which labels get
// the red asterisk treatment. Defaults match backend AddressIn schema --
// line_1, city, state, zip required; line_2 always optional.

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

export default function AddressFields({
  value,
  onPatch,
  idPrefix = "",
  legend = "Address",
  required = { line_1: true, city: true, state_code: true, zip_code: true },
}) {
  const { data: lookups } = useLookups();
  const states = lookups?.states || [];

  const stateOptions = [
    { label: "— Select state —", value: "" },
    ...states.map((s) => ({
      label: `${s.name} (${s.code})`,
      value: s.code,
    })),
  ];

  const zipError = validateZip(value.zip_code);

  return (
    <fieldset className="ds-c-fieldset ds-u-margin-bottom--4">
      <legend className="ds-h3 ds-u-margin-bottom--2">{legend}</legend>

      <TextField
        name={`${idPrefix}line_1`}
        label={req("Address line 1", required.line_1)}
        value={value.line_1 || ""}
        onChange={(e) => onPatch({ line_1: e.target.value })}
        autoComplete="address-line1"
      />

      <TextField
        name={`${idPrefix}line_2`}
        label="Address line 2"
        hint="Apartment, suite, unit, building, floor, etc."
        value={value.line_2 || ""}
        onChange={(e) => onPatch({ line_2: e.target.value })}
        autoComplete="address-line2"
        className="ds-u-margin-top--3"
      />

      <div className="ds-l-row ds-u-margin-top--3">
        <div className="ds-l-col--12 ds-l-md-col--6">
          <TextField
            name={`${idPrefix}city`}
            label={req("City", required.city)}
            value={value.city || ""}
            onChange={(e) => onPatch({ city: e.target.value })}
            autoComplete="address-level2"
          />
        </div>
        <div className="ds-l-col--12 ds-l-md-col--3">
          <Dropdown
            name={`${idPrefix}state_code`}
            label={req("State", required.state_code)}
            value={value.state_code || ""}
            onChange={(e) => onPatch({ state_code: e.target.value })}
            options={stateOptions}
            autoComplete="address-level1"
          />
        </div>
        <div className="ds-l-col--12 ds-l-md-col--3">
          <TextField
            name={`${idPrefix}zip_code`}
            label={req("ZIP code", required.zip_code)}
            value={value.zip_code || ""}
            onChange={(e) => onPatch({ zip_code: e.target.value })}
            errorMessage={zipError || undefined}
            autoComplete="postal-code"
            maxLength={10}
          />
        </div>
      </div>
    </fieldset>
  );
}
