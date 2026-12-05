(() => {
  const state = {
    patients: [],
    doctors: [],
    appointments: [],
    specializations: [],
    summary: null,
    selectedSlot: "",
  };

  const els = {
    navTabs: document.querySelectorAll(".nav-tab"),
    viewPanels: document.querySelectorAll(".view-panel"),
    toastContainer: document.getElementById("toast-container"),
    apiHealthPill: document.getElementById("api-health-pill"),

    // Overview KPIs
    kpiActiveAppts: document.getElementById("kpi-active-appts"),
    kpiApptsBreakdown: document.getElementById("kpi-appts-breakdown"),
    kpiTotalPatients: document.getElementById("kpi-total-patients"),
    kpiActivePatients: document.getElementById("kpi-active-patients"),
    kpiAvailableDoctors: document.getElementById("kpi-available-doctors"),
    kpiTotalDoctors: document.getElementById("kpi-total-doctors"),
    kpiCompletedAppts: document.getElementById("kpi-completed-appts"),
    kpiCancelledAppts: document.getElementById("kpi-cancelled-appts"),
    overviewUpcomingBody: document.getElementById("overview-upcoming-body"),
    overviewDoctorsList: document.getElementById("overview-doctors-list"),

    // Booking form
    bookingForm: document.getElementById("booking-form"),
    bookingAlert: document.getElementById("booking-alert"),
    bookPatientId: document.getElementById("book-patient-id"),
    bookSpecFilter: document.getElementById("book-specialization-filter"),
    bookDoctorId: document.getElementById("book-doctor-id"),
    bookDate: document.getElementById("book-date"),
    bookTimeSlot: document.getElementById("book-time-slot"),
    bookReason: document.getElementById("book-reason"),
    bookNotes: document.getElementById("book-notes"),
    slotGrid: document.getElementById("slot-grid"),
    slotStatusHint: document.getElementById("slot-status-hint"),
    selectedDoctorPreview: document.getElementById("selected-doctor-preview"),

    // Appointments view
    filterApptStatus: document.getElementById("filter-appt-status"),
    filterApptDoctor: document.getElementById("filter-appt-doctor"),
    filterApptDate: document.getElementById("filter-appt-date"),
    appointmentsTableBody: document.getElementById("appointments-table-body"),

    // Doctors view
    filterDoctorSearch: document.getElementById("filter-doctor-search"),
    filterDoctorSpec: document.getElementById("filter-doctor-spec"),
    filterDoctorAvail: document.getElementById("filter-doctor-avail"),
    doctorsCardGrid: document.getElementById("doctors-card-grid"),

    // Patients view
    filterPatientSearch: document.getElementById("filter-patient-search"),
    filterPatientActive: document.getElementById("filter-patient-active"),
    patientsTableBody: document.getElementById("patients-table-body"),

    // Modals
    patientModal: document.getElementById("patient-modal"),
    patientModalTitle: document.getElementById("patient-modal-title"),
    patientForm: document.getElementById("patient-form"),
    patientEditId: document.getElementById("patient-edit-id"),
    patientName: document.getElementById("patient-name"),
    patientEmail: document.getElementById("patient-email"),
    patientPhone: document.getElementById("patient-phone"),
    patientAge: document.getElementById("patient-age"),
    patientGender: document.getElementById("patient-gender"),
    patientBloodGroup: document.getElementById("patient-blood-group"),
    patientNotes: document.getElementById("patient-notes"),
    patientActive: document.getElementById("patient-active"),

    doctorModal: document.getElementById("doctor-modal"),
    doctorForm: document.getElementById("doctor-form"),
    doctorName: document.getElementById("doctor-name"),
    doctorEmail: document.getElementById("doctor-email"),
    doctorPhone: document.getElementById("doctor-phone"),
    doctorSpec: document.getElementById("doctor-specialization"),
    doctorDept: document.getElementById("doctor-department"),
    doctorExp: document.getElementById("doctor-experience"),
    doctorFee: document.getElementById("doctor-fee"),
    doctorSlots: document.getElementById("doctor-slots"),
  };

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function showToast(message, type = "success") {
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    toast.textContent = message;
    els.toastContainer.appendChild(toast);
    setTimeout(() => toast.remove(), 3600);
  }

  async function apiRequest(url, options = {}) {
    const response = await fetch(url, {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok || payload.success === false) {
      const msg = payload?.error?.message || `Request failed (${response.status})`;
      throw new Error(msg);
    }
    return payload;
  }

  function switchView(viewName) {
    els.navTabs.forEach((tab) => {
      const active = tab.dataset.view === viewName;
      tab.classList.toggle("active", active);
      tab.setAttribute("aria-selected", String(active));
    });
    els.viewPanels.forEach((panel) => {
      const active = panel.id === `view-${viewName}`;
      panel.hidden = !active;
      panel.classList.toggle("active", active);
    });
  }

  function nextWeekdayIso() {
    const d = new Date();
    d.setDate(d.getDate() + 1);
    while (d.getDay() === 0 || d.getDay() === 6) {
      d.setDate(d.getDate() + 1);
    }
    return d.toISOString().slice(0, 10);
  }

  async function loadAllData() {
    try {
      const [health, summaryRes, patientsRes, doctorsRes, specsRes, apptsRes] =
        await Promise.all([
          apiRequest("/api/health"),
          apiRequest("/api/dashboard/summary"),
          apiRequest("/api/patients"),
          apiRequest("/api/doctors"),
          apiRequest("/api/doctors/specializations"),
          apiRequest("/api/appointments"),
        ]);

      if (health?.data?.status === "healthy") {
        els.apiHealthPill.querySelector("span:last-child").textContent = "API Connected";
      }

      state.summary = summaryRes.data;
      state.patients = patientsRes.data;
      state.doctors = doctorsRes.data;
      state.specializations = specsRes.data;
      state.appointments = apptsRes.data;

      renderOverview();
      populateSelects();
      renderAppointmentsTable();
      renderDoctorsGrid();
      renderPatientsTable();
      await refreshBookingSlots();
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  function renderOverview() {
    const s = state.summary;
    if (!s) return;

    els.kpiActiveAppts.textContent = s.appointments.active;
    els.kpiApptsBreakdown.textContent = `${s.appointments.scheduled} scheduled · ${s.appointments.confirmed} confirmed`;
    els.kpiTotalPatients.textContent = s.patients.total;
    els.kpiActivePatients.textContent = `${s.patients.active} active profiles`;
    els.kpiAvailableDoctors.textContent = s.doctors.available;
    els.kpiTotalDoctors.textContent = `of ${s.doctors.total} physicians`;
    els.kpiCompletedAppts.textContent = s.appointments.completed;
    els.kpiCancelledAppts.textContent = `${s.appointments.cancelled} cancelled`;

    const upcoming = state.appointments
      .filter((a) => a.status === "scheduled" || a.status === "confirmed")
      .slice(0, 6);

    if (!upcoming.length) {
      els.overviewUpcomingBody.innerHTML =
        '<tr><td colspan="5" class="empty-cell">No active upcoming appointments.</td></tr>';
    } else {
      els.overviewUpcomingBody.innerHTML = upcoming
        .map(
          (appt) => `
          <tr>
            <td><strong>${escapeHtml(appt.patient_name || appt.patient_id)}</strong></td>
            <td>
              <div>${escapeHtml(appt.doctor_name || appt.doctor_id)}</div>
              <div class="small-text muted">${escapeHtml(appt.doctor_specialization || "")}</div>
            </td>
            <td>${escapeHtml(appt.appointment_date)} · <strong>${escapeHtml(appt.time_slot)}</strong></td>
            <td><span class="badge badge-${escapeHtml(appt.status)}">${escapeHtml(appt.status.replace("_", " "))}</span></td>
            <td>
              <div class="action-group">
                ${appt.status === "scheduled" ? `<button class="btn btn-xs btn-success-soft" data-appt-action="confirmed" data-id="${escapeHtml(appt.id)}">Confirm</button>` : ""}
                <button class="btn btn-xs btn-danger-soft" data-appt-cancel="${escapeHtml(appt.id)}">Cancel</button>
              </div>
            </td>
          </tr>
        `
        )
        .join("");
    }

    const activeDoctors = state.doctors.slice(0, 5);
    if (!activeDoctors.length) {
      els.overviewDoctorsList.innerHTML = '<p class="muted">No doctors found.</p>';
    } else {
      els.overviewDoctorsList.innerHTML = activeDoctors
        .map(
          (doc) => `
          <div class="mini-doctor-item">
            <div>
              <strong>${escapeHtml(doc.name)}</strong>
              <div class="small-text muted">${escapeHtml(doc.specialization)} · $${doc.consultation_fee}</div>
            </div>
            <span class="badge ${doc.is_available ? "badge-available" : "badge-unavailable"}">
              ${doc.is_available ? "Available" : "Unavailable"}
            </span>
          </div>
        `
        )
        .join("");
    }
  }

  function populateSelects() {
    const selectedPatient = els.bookPatientId.value;
    const selectedDoctor = els.bookDoctorId.value;
    const selectedSpecFilter = els.bookSpecFilter.value;

    const activePatients = state.patients.filter((p) => p.is_active);
    els.bookPatientId.innerHTML =
      '<option value="">Select a patient...</option>' +
      activePatients
        .map(
          (p) =>
            `<option value="${escapeHtml(p.id)}">${escapeHtml(p.name)} (${escapeHtml(p.email)})</option>`
        )
        .join("");
    if (selectedPatient) els.bookPatientId.value = selectedPatient;

    const specOptions =
      '<option value="">All Specializations</option>' +
      state.specializations
        .map((sp) => `<option value="${escapeHtml(sp)}">${escapeHtml(sp)}</option>`)
        .join("");
    els.bookSpecFilter.innerHTML = specOptions;
    els.filterDoctorSpec.innerHTML = specOptions;
    if (selectedSpecFilter) els.bookSpecFilter.value = selectedSpecFilter;

    populateBookingDoctors(selectedDoctor);

    const apptDoctorFilterVal = els.filterApptDoctor.value;
    els.filterApptDoctor.innerHTML =
      '<option value="">All Doctors</option>' +
      state.doctors
        .map((d) => `<option value="${escapeHtml(d.id)}">${escapeHtml(d.name)}</option>`)
        .join("");
    if (apptDoctorFilterVal) els.filterApptDoctor.value = apptDoctorFilterVal;
  }

  function populateBookingDoctors(preserveId = "") {
    const specFilter = els.bookSpecFilter.value.toLowerCase();
    const filtered = state.doctors.filter(
      (d) => !specFilter || d.specialization.toLowerCase() === specFilter
    );

    els.bookDoctorId.innerHTML =
      '<option value="">Select a doctor...</option>' +
      filtered
        .map((d) => {
          const statusTag = d.is_available ? "" : " [Unavailable]";
          return `<option value="${escapeHtml(d.id)}">${escapeHtml(d.name)} — ${escapeHtml(d.specialization)}${statusTag}</option>`;
        })
        .join("");

    if (preserveId && filtered.some((d) => d.id === preserveId)) {
      els.bookDoctorId.value = preserveId;
    }
    renderSelectedDoctorPreview();
  }

  function renderSelectedDoctorPreview() {
    const doc = state.doctors.find((d) => d.id === els.bookDoctorId.value);
    if (!doc) {
      els.selectedDoctorPreview.innerHTML =
        '<p class="muted">Pick a doctor from the form to review consultation fees, working days, and department details.</p>';
      return;
    }

    els.selectedDoctorPreview.innerHTML = `
      <div>
        <span class="badge ${doc.is_available ? "badge-available" : "badge-unavailable"}">
          ${doc.is_available ? "Available for Booking" : "Currently Unavailable"}
        </span>
        <h4 style="margin: 0.6rem 0 0.2rem;">${escapeHtml(doc.name)}</h4>
        <div class="spec-tag">${escapeHtml(doc.specialization)}</div>
      </div>
      <div class="preview-meta-list">
        <div class="preview-meta-item"><span>Department</span><strong>${escapeHtml(doc.department)}</strong></div>
        <div class="preview-meta-item"><span>Experience</span><strong>${doc.experience_years} yrs</strong></div>
        <div class="preview-meta-item"><span>Consultation Fee</span><strong>$${doc.consultation_fee.toFixed(2)}</strong></div>
        <div class="preview-meta-item"><span>Working Days</span><strong>${escapeHtml(doc.available_days.join(", "))}</strong></div>
      </div>
    `;
  }

  async function refreshBookingSlots() {
    const doctorId = els.bookDoctorId.value;
    const apptDate = els.bookDate.value;
    state.selectedSlot = "";
    els.bookTimeSlot.value = "";

    if (!doctorId || !apptDate) {
      els.slotGrid.innerHTML = "";
      els.slotStatusHint.textContent =
        "Choose a doctor and date to inspect real-time slot availability.";
      return;
    }

    try {
      const res = await apiRequest(
        `/api/doctors/${encodeURIComponent(doctorId)}/slots?date=${encodeURIComponent(apptDate)}`
      );
      const info = res.data;

      if (!info.is_available) {
        els.slotStatusHint.textContent = `${info.doctor_name} is currently marked unavailable.`;
        els.slotGrid.innerHTML = "";
        return;
      }

      if (!info.works_on_day) {
        els.slotStatusHint.textContent = `${info.doctor_name} does not consult on ${info.weekday}.`;
        els.slotGrid.innerHTML = "";
        return;
      }

      const bookedSet = new Set(info.booked_slots);
      els.slotStatusHint.textContent = `${info.available_slots.length} of ${info.all_slots.length} slots open on ${info.weekday} (${info.date}).`;
      els.slotGrid.innerHTML = info.all_slots
        .map((slot) => {
          const isBooked = bookedSet.has(slot);
          return `
            <button
              type="button"
              class="slot-btn ${isBooked ? "booked" : ""}"
              data-slot="${escapeHtml(slot)}"
              ${isBooked ? "disabled title='Already booked'" : ""}
            >
              ${escapeHtml(slot)}
            </button>
          `;
        })
        .join("");
    } catch (err) {
      els.slotStatusHint.textContent = err.message;
      els.slotGrid.innerHTML = "";
    }
  }

  function renderAppointmentsTable() {
    const statusFilter = els.filterApptStatus.value;
    const doctorFilter = els.filterApptDoctor.value;
    const dateFilter = els.filterApptDate.value;

    const filtered = state.appointments.filter((a) => {
      if (statusFilter && a.status !== statusFilter) return false;
      if (doctorFilter && a.doctor_id !== doctorFilter) return false;
      if (dateFilter && a.appointment_date !== dateFilter) return false;
      return true;
    });

    if (!filtered.length) {
      els.appointmentsTableBody.innerHTML =
        '<tr><td colspan="7" class="empty-cell">No appointments match your filters.</td></tr>';
      return;
    }

    els.appointmentsTableBody.innerHTML = filtered
      .map((appt) => {
        const actions = [];
        if (appt.status === "scheduled") {
          actions.push(
            `<button class="btn btn-xs btn-outline" data-appt-action="confirmed" data-id="${escapeHtml(appt.id)}">Confirm</button>`
          );
        }
        if (appt.status === "scheduled" || appt.status === "confirmed") {
          actions.push(
            `<button class="btn btn-xs btn-success-soft" data-appt-action="completed" data-id="${escapeHtml(appt.id)}">Complete</button>`
          );
          actions.push(
            `<button class="btn btn-xs btn-ghost" data-appt-action="no_show" data-id="${escapeHtml(appt.id)}">No Show</button>`
          );
          actions.push(
            `<button class="btn btn-xs btn-danger-soft" data-appt-cancel="${escapeHtml(appt.id)}">Cancel</button>`
          );
        }
        return `
          <tr>
            <td><strong>${escapeHtml(appt.patient_name || appt.patient_id)}</strong></td>
            <td>
              <div>${escapeHtml(appt.doctor_name || appt.doctor_id)}</div>
              <div class="small-text muted">${escapeHtml(appt.doctor_specialization || "")}</div>
            </td>
            <td>${escapeHtml(appt.appointment_date)}</td>
            <td><strong>${escapeHtml(appt.time_slot)}</strong></td>
            <td>${escapeHtml(appt.reason)}</td>
            <td><span class="badge badge-${escapeHtml(appt.status)}">${escapeHtml(appt.status.replace("_", " "))}</span></td>
            <td><div class="action-group">${actions.join("") || '<span class="muted small-text">Finalized</span>'}</div></td>
          </tr>
        `;
      })
      .join("");
  }

  function renderDoctorsGrid() {
    const search = els.filterDoctorSearch.value.trim().toLowerCase();
    const spec = els.filterDoctorSpec.value.toLowerCase();
    const avail = els.filterDoctorAvail.value;

    const filtered = state.doctors.filter((d) => {
      if (spec && d.specialization.toLowerCase() !== spec) return false;
      if (avail === "true" && !d.is_available) return false;
      if (avail === "false" && d.is_available) return false;
      if (search) {
        const hay = `${d.name} ${d.specialization} ${d.department}`.toLowerCase();
        if (!hay.includes(search)) return false;
      }
      return true;
    });

    if (!filtered.length) {
      els.doctorsCardGrid.innerHTML = '<p class="muted">No doctors match your criteria.</p>';
      return;
    }

    els.doctorsCardGrid.innerHTML = filtered
      .map(
        (doc) => `
        <article class="doctor-card">
          <div class="doctor-card-top">
            <div>
              <h4>${escapeHtml(doc.name)}</h4>
              <span class="spec-tag">${escapeHtml(doc.specialization)} · ${escapeHtml(doc.department)}</span>
            </div>
            <span class="badge ${doc.is_available ? "badge-available" : "badge-unavailable"}">
              ${doc.is_available ? "Available" : "Unavailable"}
            </span>
          </div>
          <div class="doctor-stats">
            <span>${doc.experience_years} yrs exp.</span>
            <span>Fee: $${doc.consultation_fee.toFixed(2)}</span>
          </div>
          <div class="small-text muted">Days: ${escapeHtml(doc.available_days.join(", "))}</div>
          <div class="slot-chips">
            ${doc.available_slots.map((s) => `<span class="slot-chip">${escapeHtml(s)}</span>`).join("")}
          </div>
          <div class="action-group">
            <button
              type="button"
              class="btn btn-xs ${doc.is_available ? "btn-danger-soft" : "btn-success-soft"}"
              data-toggle-doctor="${escapeHtml(doc.id)}"
              data-next-avail="${String(!doc.is_available)}"
            >
              ${doc.is_available ? "Mark Unavailable" : "Mark Available"}
            </button>
            <button
              type="button"
              class="btn btn-xs btn-outline"
              data-book-doctor="${escapeHtml(doc.id)}"
            >
              Book Visit
            </button>
          </div>
        </article>
      `
      )
      .join("");
  }

  function renderPatientsTable() {
    const search = els.filterPatientSearch.value.trim().toLowerCase();
    const activeFilter = els.filterPatientActive.value;

    const filtered = state.patients.filter((p) => {
      if (activeFilter === "true" && !p.is_active) return false;
      if (activeFilter === "false" && p.is_active) return false;
      if (search) {
        const hay = `${p.name} ${p.email} ${p.phone}`.toLowerCase();
        if (!hay.includes(search)) return false;
      }
      return true;
    });

    if (!filtered.length) {
      els.patientsTableBody.innerHTML =
        '<tr><td colspan="7" class="empty-cell">No patients match your search.</td></tr>';
      return;
    }

    els.patientsTableBody.innerHTML = filtered
      .map(
        (p) => `
        <tr>
          <td><strong>${escapeHtml(p.name)}</strong></td>
          <td>
            <div>${escapeHtml(p.email)}</div>
            <div class="small-text muted">${escapeHtml(p.phone)}</div>
          </td>
          <td>${p.age} yrs · ${escapeHtml(p.gender)}</td>
          <td>${escapeHtml(p.blood_group || "—")}</td>
          <td>${escapeHtml(p.medical_notes || "—")}</td>
          <td>
            <span class="badge ${p.is_active ? "badge-available" : "badge-unavailable"}">
              ${p.is_active ? "Active" : "Inactive"}
            </span>
          </td>
          <td>
            <div class="action-group">
              <button class="btn btn-xs btn-ghost" data-edit-patient="${escapeHtml(p.id)}">Edit</button>
              <button class="btn btn-xs btn-outline" data-book-patient="${escapeHtml(p.id)}">Book</button>
              <button class="btn btn-xs btn-danger-soft" data-delete-patient="${escapeHtml(p.id)}">Delete</button>
            </div>
          </td>
        </tr>
      `
      )
      .join("");
  }

  function openPatientModal(patient = null) {
    els.patientEditId.value = patient ? patient.id : "";
    els.patientModalTitle.textContent = patient ? "Edit Patient Profile" : "Register New Patient";
    els.patientName.value = patient ? patient.name : "";
    els.patientEmail.value = patient ? patient.email : "";
    els.patientPhone.value = patient ? patient.phone : "";
    els.patientAge.value = patient ? patient.age : "";
    els.patientGender.value = patient ? patient.gender : "female";
    els.patientBloodGroup.value = patient?.blood_group || "";
    els.patientNotes.value = patient?.medical_notes || "";
    els.patientActive.checked = patient ? Boolean(patient.is_active) : true;
    els.patientModal.hidden = false;
  }

  function bindEvents() {
    els.navTabs.forEach((tab) => {
      tab.addEventListener("click", () => switchView(tab.dataset.view));
    });

    document.querySelectorAll("[data-jump-view]").forEach((btn) => {
      btn.addEventListener("click", () => switchView(btn.dataset.jumpView));
    });

    document.getElementById("quick-book-btn").addEventListener("click", () => {
      switchView("booking");
    });

    document.getElementById("booking-new-patient-btn").addEventListener("click", () => {
      openPatientModal(null);
    });

    document.getElementById("open-patient-modal-btn").addEventListener("click", () => {
      openPatientModal(null);
    });

    document.getElementById("open-doctor-modal-btn").addEventListener("click", () => {
      els.doctorForm.reset();
      els.doctorModal.hidden = false;
    });

    document.querySelectorAll("[data-close-modal]").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.getElementById(btn.dataset.closeModal).hidden = true;
      });
    });

    els.bookSpecFilter.addEventListener("change", () => {
      populateBookingDoctors(els.bookDoctorId.value);
      refreshBookingSlots();
    });

    els.bookDoctorId.addEventListener("change", () => {
      renderSelectedDoctorPreview();
      refreshBookingSlots();
    });

    els.bookDate.addEventListener("change", refreshBookingSlots);

    els.slotGrid.addEventListener("click", (event) => {
      const btn = event.target.closest(".slot-btn");
      if (!btn || btn.disabled) return;
      els.slotGrid.querySelectorAll(".slot-btn").forEach((b) => b.classList.remove("selected"));
      btn.classList.add("selected");
      state.selectedSlot = btn.dataset.slot;
      els.bookTimeSlot.value = state.selectedSlot;
      els.bookingAlert.hidden = true;
    });

    document.getElementById("reset-booking-btn").addEventListener("click", () => {
      els.bookingForm.reset();
      els.bookDate.value = nextWeekdayIso();
      els.bookingAlert.hidden = true;
      renderSelectedDoctorPreview();
      refreshBookingSlots();
    });

    els.bookingForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      els.bookingAlert.hidden = true;

      if (!els.bookTimeSlot.value) {
        els.bookingAlert.textContent = "Please select an available time slot before booking.";
        els.bookingAlert.hidden = false;
        return;
      }

      try {
        const res = await apiRequest("/api/appointments", {
          method: "POST",
          body: JSON.stringify({
            patient_id: els.bookPatientId.value,
            doctor_id: els.bookDoctorId.value,
            appointment_date: els.bookDate.value,
            time_slot: els.bookTimeSlot.value,
            reason: els.bookReason.value,
            notes: els.bookNotes.value || null,
          }),
        });
        showToast(res.message || "Appointment booked successfully.");
        els.bookReason.value = "";
        els.bookNotes.value = "";
        await loadAllData();
        switchView("appointments");
      } catch (err) {
        els.bookingAlert.textContent = err.message;
        els.bookingAlert.hidden = false;
        showToast(err.message, "error");
      }
    });

    // Appointment actions delegation (overview + appointments table)
    document.body.addEventListener("click", async (event) => {
      const statusBtn = event.target.closest("[data-appt-action]");
      if (statusBtn) {
        try {
          const res = await apiRequest(
            `/api/appointments/${encodeURIComponent(statusBtn.dataset.id)}/status`,
            {
              method: "PATCH",
              body: JSON.stringify({ status: statusBtn.dataset.apptAction }),
            }
          );
          showToast(res.message);
          await loadAllData();
        } catch (err) {
          showToast(err.message, "error");
        }
        return;
      }

      const cancelBtn = event.target.closest("[data-appt-cancel]");
      if (cancelBtn) {
        try {
          const res = await apiRequest(
            `/api/appointments/${encodeURIComponent(cancelBtn.dataset.apptCancel)}`,
            {
              method: "DELETE",
              body: JSON.stringify({ cancellation_reason: "Cancelled via dashboard" }),
            }
          );
          showToast(res.message);
          await loadAllData();
        } catch (err) {
          showToast(err.message, "error");
        }
        return;
      }

      const toggleDocBtn = event.target.closest("[data-toggle-doctor]");
      if (toggleDocBtn) {
        try {
          const nextAvail = toggleDocBtn.dataset.nextAvail === "true";
          const res = await apiRequest(
            `/api/doctors/${encodeURIComponent(toggleDocBtn.dataset.toggleDoctor)}/availability`,
            {
              method: "PATCH",
              body: JSON.stringify({ is_available: nextAvail }),
            }
          );
          showToast(res.message);
          await loadAllData();
        } catch (err) {
          showToast(err.message, "error");
        }
        return;
      }

      const bookDocBtn = event.target.closest("[data-book-doctor]");
      if (bookDocBtn) {
        els.bookSpecFilter.value = "";
        populateBookingDoctors(bookDocBtn.dataset.bookDoctor);
        switchView("booking");
        await refreshBookingSlots();
        return;
      }

      const editPatientBtn = event.target.closest("[data-edit-patient]");
      if (editPatientBtn) {
        const patient = state.patients.find((p) => p.id === editPatientBtn.dataset.editPatient);
        if (patient) openPatientModal(patient);
        return;
      }

      const bookPatientBtn = event.target.closest("[data-book-patient]");
      if (bookPatientBtn) {
        els.bookPatientId.value = bookPatientBtn.dataset.bookPatient;
        switchView("booking");
        return;
      }

      const deletePatientBtn = event.target.closest("[data-delete-patient]");
      if (deletePatientBtn) {
        try {
          const res = await apiRequest(
            `/api/patients/${encodeURIComponent(deletePatientBtn.dataset.deletePatient)}`,
            { method: "DELETE" }
          );
          showToast(res.message);
          await loadAllData();
        } catch (err) {
          showToast(err.message, "error");
        }
      }
    });

    // Filters
    [els.filterApptStatus, els.filterApptDoctor, els.filterApptDate].forEach((el) =>
      el.addEventListener("change", renderAppointmentsTable)
    );
    document.getElementById("clear-appt-filters-btn").addEventListener("click", () => {
      els.filterApptStatus.value = "";
      els.filterApptDoctor.value = "";
      els.filterApptDate.value = "";
      renderAppointmentsTable();
    });

    els.filterDoctorSearch.addEventListener("input", renderDoctorsGrid);
    els.filterDoctorSpec.addEventListener("change", renderDoctorsGrid);
    els.filterDoctorAvail.addEventListener("change", renderDoctorsGrid);

    els.filterPatientSearch.addEventListener("input", renderPatientsTable);
    els.filterPatientActive.addEventListener("change", renderPatientsTable);

    // Patient Modal Form
    els.patientForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const editId = els.patientEditId.value;
      const body = {
        name: els.patientName.value,
        email: els.patientEmail.value,
        phone: els.patientPhone.value,
        age: Number.parseInt(els.patientAge.value, 10),
        gender: els.patientGender.value,
        blood_group: els.patientBloodGroup.value || null,
        medical_notes: els.patientNotes.value || null,
        is_active: els.patientActive.checked,
      };
      try {
        const res = editId
          ? await apiRequest(`/api/patients/${encodeURIComponent(editId)}`, {
              method: "PUT",
              body: JSON.stringify(body),
            })
          : await apiRequest("/api/patients", {
              method: "POST",
              body: JSON.stringify(body),
            });
        els.patientModal.hidden = true;
        showToast(res.message);
        await loadAllData();
        if (!editId && res.data?.id) {
          els.bookPatientId.value = res.data.id;
        }
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    // Doctor Modal Form
    els.doctorForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const checkedDays = Array.from(
        document.querySelectorAll("#doctor-days-checks input:checked")
      ).map((input) => input.value);
      const slots = els.doctorSlots.value
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);

      try {
        const res = await apiRequest("/api/doctors", {
          method: "POST",
          body: JSON.stringify({
            name: els.doctorName.value,
            email: els.doctorEmail.value,
            phone: els.doctorPhone.value,
            specialization: els.doctorSpec.value,
            department: els.doctorDept.value,
            experience_years: Number.parseInt(els.doctorExp.value || "1", 10),
            consultation_fee: Number.parseFloat(els.doctorFee.value || "100"),
            available_days: checkedDays,
            available_slots: slots,
            is_available: true,
          }),
        });
        els.doctorModal.hidden = true;
        showToast(res.message);
        await loadAllData();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  }

  els.bookDate.value = nextWeekdayIso();
  bindEvents();
  loadAllData();
})();
