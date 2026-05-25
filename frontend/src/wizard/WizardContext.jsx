import {
  createContext,
  useContext,
  useReducer,
  useMemo,
  useCallback,
} from "react";

// State shape mirrors the POST /api/v1/complaints body, so Step 6 (Review)
// can render directly from state and submission is a one-liner.
//
// Fields use snake_case to match backend payload — saves transformation at
// submit time. Cost: form field components do `state.complainant.first_name`,
// which is fine in JSX.

const initialAddress = {
  line_1: "",
  line_2: "",
  city: "",
  state_code: "",
  zip_code: "",
};

const initialComplainant = {
  // anonymity toggle (UI-only -- maps to consent_to_share_info)
  is_anonymous: false,

  // organization
  org_name: "",
  org_type_id: null,
  org_type_other: "",
  org_role: "",
  org_phone: "",

  // personal
  title_id: null,
  first_name: "",
  middle_initial: "",
  last_name: "",

  // address
  address: { ...initialAddress },

  // contact
  email: "",
  contact_phone: "",
  cell_phone: "",
};

const initialFae = {
  // same shape as complainant minus anonymity
  org_name: "",
  org_type_id: null,
  org_type_other: "",
  org_role: "",
  org_phone: "",
  title_id: null,
  first_name: "",
  middle_initial: "",
  last_name: "",
  address: { ...initialAddress },
  email: "",
  contact_phone: "",
  cell_phone: "",
};

const initialComplaint = {
  complaint_type_id: null,
  transaction_type_id: null,
  description: "",
  actions_taken: "",
  incident_date: "",
  previous_tracking_id: "",
};

const initialState = {
  // session bookkeeping (not submitted)
  verified_email: null, // set after guest verification succeeds
  highest_step_reached_index: 0, // gates forward navigation

  // submission payload sections
  complaint: { ...initialComplaint },
  complainant: { ...initialComplainant },
  filed_against_entity: { ...initialFae },

  // attachments: array of { staged_attachment_id, original_filename, ... }
  staged_attachments: [],

  // confirmation state (populated after submit)
  submission: null, // { complaint_id, tracking_id, status, ... }
};

// --- Reducer -----------------------------------------------------------------

function reducer(state, action) {
  switch (action.type) {
    case "SET_VERIFIED_EMAIL":
      // Also pre-fill complainant email -- common case.
      return {
        ...state,
        verified_email: action.email,
        complainant: { ...state.complainant, email: action.email },
      };

    case "MARK_STEP_REACHED":
      return {
        ...state,
        highest_step_reached_index: Math.max(
          state.highest_step_reached_index,
          action.index
        ),
      };

    case "PATCH_COMPLAINT": {
      const next = { ...state.complaint, ...action.patch };
      // If complaint_type_id is being changed to a different value, the
      // previously-chosen transaction_type_id no longer applies (Step 3's
      // transaction list is filtered by complaint type). Clear it.
      if (
        "complaint_type_id" in action.patch &&
        action.patch.complaint_type_id !== state.complaint.complaint_type_id
      ) {
        next.transaction_type_id = null;
      }
      return { ...state, complaint: next };
    }

    case "PATCH_COMPLAINANT":
      return {
        ...state,
        complainant: { ...state.complainant, ...action.patch },
      };

    case "PATCH_COMPLAINANT_ADDRESS":
      return {
        ...state,
        complainant: {
          ...state.complainant,
          address: { ...state.complainant.address, ...action.patch },
        },
      };

    case "PATCH_FAE":
      return {
        ...state,
        filed_against_entity: {
          ...state.filed_against_entity,
          ...action.patch,
        },
      };

    case "PATCH_FAE_ADDRESS":
      return {
        ...state,
        filed_against_entity: {
          ...state.filed_against_entity,
          address: {
            ...state.filed_against_entity.address,
            ...action.patch,
          },
        },
      };

    case "ADD_ATTACHMENT":
      return {
        ...state,
        staged_attachments: [...state.staged_attachments, action.attachment],
      };

    case "REMOVE_ATTACHMENT":
      return {
        ...state,
        staged_attachments: state.staged_attachments.filter(
          (a) => a.staged_attachment_id !== action.staged_attachment_id
        ),
      };

    case "SET_SUBMISSION":
      return { ...state, submission: action.submission };

    case "RESET":
      return initialState;

    default:
      return state;
  }
}

// --- Context plumbing --------------------------------------------------------

const WizardContext = createContext(null);

export function WizardProvider({ children }) {
  const [state, dispatch] = useReducer(reducer, initialState);

  // Action creators -- give callers a clean API without action-type strings
  // leaking everywhere. useCallback so consumers don't re-render on every
  // parent render.
  const actions = useMemo(
    () => ({
      setVerifiedEmail: (email) =>
        dispatch({ type: "SET_VERIFIED_EMAIL", email }),
      markStepReached: (index) =>
        dispatch({ type: "MARK_STEP_REACHED", index }),
      patchComplaint: (patch) => dispatch({ type: "PATCH_COMPLAINT", patch }),
      patchComplainant: (patch) =>
        dispatch({ type: "PATCH_COMPLAINANT", patch }),
      patchComplainantAddress: (patch) =>
        dispatch({ type: "PATCH_COMPLAINANT_ADDRESS", patch }),
      patchFae: (patch) => dispatch({ type: "PATCH_FAE", patch }),
      patchFaeAddress: (patch) =>
        dispatch({ type: "PATCH_FAE_ADDRESS", patch }),
      addAttachment: (attachment) =>
        dispatch({ type: "ADD_ATTACHMENT", attachment }),
      removeAttachment: (staged_attachment_id) =>
        dispatch({ type: "REMOVE_ATTACHMENT", staged_attachment_id }),
      setSubmission: (submission) =>
        dispatch({ type: "SET_SUBMISSION", submission }),
      reset: () => dispatch({ type: "RESET" }),
    }),
    []
  );

  const value = useMemo(() => ({ state, actions }), [state, actions]);

  return (
    <WizardContext.Provider value={value}>{children}</WizardContext.Provider>
  );
}

export function useWizard() {
  const ctx = useContext(WizardContext);
  if (!ctx) {
    throw new Error("useWizard must be used inside <WizardProvider>");
  }
  return ctx;
}
