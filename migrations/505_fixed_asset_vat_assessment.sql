-- Capitalising a purchase in the books is not the VAT capital-good test: below EUR 1,000
-- excl. VAT per customary commercial unit the VAT is deducted as on a current purchase
-- (VAT RD no. 3 art. 6; Ministerial Decree no. 1 of 2 September 1980 art. 1). A bank-linked
-- asset whose document is on grid 81/82 is accepted only with this reasoned assessment and
-- the unit cost it rests on. Both NULL = the default rule (grid 83). Existing rows stay NULL.
ALTER TABLE fixed_assets ADD COLUMN vat_capital_good_assessment TEXT;
ALTER TABLE fixed_assets ADD COLUMN vat_unit_cost_excl_vat TEXT;
