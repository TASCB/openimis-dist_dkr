# Review Public Works registration

The review uses the `review/public-works-registration` branch in this repository
and in the TASCB Public Works backend and frontend repositories. Check them out
as sibling directories with their original repository names. The backend
preview applies the [native social protection changes](patches/public-works-social-protection.patch)
to the installed openIMIS 25.10 dependency. The patch includes the migration
that lets Programs store the 75,000-household limit.

The preview builds on the existing TASAFMIS Docker development images
`tasaf/openimis-be:dev`, `tasaf/openimis-fe:dependencies`, and
`tasaf/openimis-fe:dev`. It also uses the workspace's
`openimis-fe-tasaf_common-compat_js` checkout. Use the regular TASAFMIS
development setup for the databases, local configuration, and base images.

From this repository, add `compose.pwp-preview.yml` as the last file in your
development Compose invocation and build the backend and frontend. Apply the
`social_protection` and `public_works_programs` Django migrations before
starting the preview services.

The configured Public Works program and household data are database records.
The review branches carry source and migrations. In the deployed review
environment, open Programs, select **PWP — Public Works**, and open
**Household registration**. The registration tab lets you edit the PAA or
district selection and the PMT cutoff, preview eligible households, and
register them. It enforces the 75,000-household limit, a score strictly above
the cutoff, and at least one member aged 18–65 on the day of registration.
Changes to criteria apply to subsequent registrations.
