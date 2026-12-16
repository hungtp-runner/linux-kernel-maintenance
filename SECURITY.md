# Safety and trust boundaries

- The CLI reads bounded local JSON and prints a report. It contains no remote
  executor, package manager, reboot, snapshot, module operation or apply mode.
  It must never be presented as an automated kernel patcher.
- Inputs, approval booleans, identity labels, boot IDs and timestamps are
  operator-supplied and not cryptographically attested. Editing JSON can make a
  report pass; the gate is not an authorization or audit-integrity boundary.
  Real approval/evidence records must be retained independently.
- No CVE feed, fixed-version database, distro support lookup or repository
  resolution is implemented. Do not infer vulnerability status from version
  strings, a missing reboot marker, a loaded-module list or a passing report.
- No module load/unload is used as a test. A command described as an assessment
  can still mutate system state; review collection scripts independently before
  any real use. None from a corporate source is executed or shipped here.
- Package/kernel expectations are supplied by a reviewed vendor-specific plan.
  Exact equality is checked; correct source, signing, GA/HWE/OEM family, package
  dependencies, Secure Boot and DKMS compatibility are not discovered by code.
- Backups, restoration rehearsals and console access are declarations, not
  independently tested integrations. A hypervisor snapshot is not automatically
  an application-consistent backup or a valid recovery strategy.
- The gate rejects containers as evidence of a maintained host. Running tests
  in Docker proves Python logic only, not host kernel isolation or reboot success.
- Store genuine evidence in restricted local/ directories outside Git, with
  appropriate encryption, retention and redaction. Reports contain host labels,
  service names and operational state; do not publish them as public samples.
  Set directory/file permissions before any shell redirection.
- Input files are limited to 64 KiB each. Only local, operator-controlled files
  should be supplied; this is not an internet-facing document-processing service.

No production change, vulnerability remediation or compliance certification is
claimed by this artifact.
