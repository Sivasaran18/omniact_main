"""OMNIACT — Test User Constraint Extraction, Factual Content, and Discovery Cards in PPTX Generation."""

import os
import unittest
from pathlib import Path
from pptx import Presentation

from ecosystem_documents import user_workspace
from dynamic_intent_parser import parse_user_request, extract_explicit_constraints
from dynamic_pptx_engine import generate_presentation
import content_verification_gate as cvg


class PPTXDiscoveryConstraintsTests(unittest.TestCase):
    def setUp(self):
        self.user_id = "test_jwst_verifier"
        self.ws = user_workspace(self.user_id)
        self.gen_dir = self.ws / "generated"
        self.gen_dir.mkdir(parents=True, exist_ok=True)

    def test_01_constraint_extraction_jwst(self):
        """Verify explicit constraint extraction on user prompt."""
        prompt = "Create a 3-slide PPT about the James Webb Space Telescope's major discoveries, including source links and dates."
        parsed = parse_user_request(prompt)

        self.assertEqual(parsed.artifact_type, "pptx")
        self.assertEqual(parsed.target_slides, 3)
        self.assertTrue(parsed.require_discoveries)
        self.assertTrue(parsed.require_dates)
        self.assertTrue(parsed.require_sources)
        self.assertIn("James Webb Space Telescope", parsed.topic)
        self.assertNotIn("including source links", parsed.topic.lower())

    def test_02_jwst_pptx_generation_and_verification(self):
        """Generate and verify 3-slide JWST presentation with discoveries, dates, and source links."""
        prompt = "Create a 3-slide PPT about the James Webb Space Telescope's major discoveries, including source links and dates."
        parsed = parse_user_request(prompt)

        res = generate_presentation(
            user_id=self.user_id,
            topic=parsed.topic,
            num_slides=parsed.target_slides,
            message=prompt,
            output_filename="james_webb_space_telescope.pptx",
        )

        self.assertTrue(res["ok"], f"Generation failed: {res.get('error_message')}")
        self.assertTrue(res["verified"])
        self.assertEqual(res["slide_count"], 3)

        pptx_path = res["path"]
        self.assertTrue(os.path.exists(pptx_path))

        # Verification Gate
        vr = cvg.verify_pptx_content(pptx_path, parsed.topic, 3, message=prompt)
        self.assertTrue(vr.is_valid, f"Verification gate failed: {vr.error_message}")

        # Deep inspection of all 3 slides
        prs = Presentation(pptx_path)
        self.assertEqual(len(prs.slides), 3)

        slide_texts = []
        slide_hyperlinks = []
        for idx, slide in enumerate(prs.slides):
            text_chunks = []
            links = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    text_chunks.append(shape.text_frame.text)
                    for p in shape.text_frame.paragraphs:
                        for r in p.runs:
                            if hasattr(r, "hyperlink") and r.hyperlink and r.hyperlink.address:
                                links.append(r.hyperlink.address)
                if shape.has_table:
                    for row in shape.table.rows:
                        for cell in row.cells:
                            text_chunks.append(cell.text)
            st = "\n".join(text_chunks)
            slide_texts.append(st)
            slide_hyperlinks.append(links)

            # Every slide must have >= 150 chars (no empty slide)
            self.assertGreaterEqual(len(st.strip()), 150, f"Slide {idx + 1} has insufficient content")
            # Every slide must have a date
            self.assertTrue(
                any(yr in st for yr in ("2022", "2023", "2024")),
                f"Slide {idx + 1} lacks observation/discovery year: {st[:100]}"
            )
            # Every slide must have source link (either in text or in hyperlink runs)
            self.assertTrue(
                "http" in st or len(links) > 0,
                f"Slide {idx + 1} lacks verifiable source link"
            )

        # Slide 1: Cosmic Dawn (JADES-GS-z14-0 or SMACS 0723)
        self.assertTrue(
            any(k in slide_texts[0].lower() for k in ("jades", "smacs", "cosmic dawn", "galaxy")),
            f"Slide 1 did not cover cosmic dawn / early galaxies: {slide_texts[0]}"
        )

        # Slide 2: Exoplanets (WASP-39b or K2-18b)
        self.assertTrue(
            any(k in slide_texts[1].lower() for k in ("wasp", "k2-18", "exoplanet", "carbon dioxide", "co2")),
            f"Slide 2 did not cover exoplanets / biosignatures: {slide_texts[1]}"
        )

        # Slide 3: Supermassive Black Holes or Protostellar Outflow
        self.assertTrue(
            any(k in slide_texts[2].lower() for k in ("gn-z11", "herbig-haro", "hh 211", "pillars of creation", "black hole")),
            f"Slide 3 did not cover black holes / stellar objects: {slide_texts[2]}"
        )

    def test_03_truthful_scientific_citations_and_dates(self):
        """Verify strict factual accuracy, canonical URLs, and distinct date provenance."""
        from source_citation_resolver import validate_source_url, CANONICAL_SCIENTIFIC_REGISTRY

        pptx_path = str(self.gen_dir / "james_webb_space_telescope.pptx")
        self.assertTrue(os.path.exists(pptx_path))

        prs = Presentation(pptx_path)
        all_text = ""
        all_links = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if shape.has_text_frame:
                    all_text += "\n" + shape.text_frame.text
                    for p in shape.text_frame.paragraphs:
                        for r in p.runs:
                            if hasattr(r, "hyperlink") and r.hyperlink and r.hyperlink.address:
                                all_links.append(r.hyperlink.address)

        lower_text = all_text.lower()

        # 1. Zero Broken URLs: Every single extracted hyperlink must return valid
        self.assertGreaterEqual(len(all_links), 3, "Presentation must contain at least 3 hyperlinks")
        for link in all_links:
            is_valid, code, final_url, err = validate_source_url(link)
            self.assertTrue(is_valid, f"Hyperlink {link} failed validation: {err} (HTTP {code})")
            # Must not be generic root
            self.assertNotIn(link.rstrip("/"), ["https://science.nasa.gov", "https://www.nasa.gov", "https://esawebb.org"])

        # 2. GN-z11: Must credit Hubble Space Telescope (2016) as original discovery
        self.assertIn("gn-z11", lower_text)
        self.assertTrue(
            "hubble" in lower_text or "2016" in lower_text,
            "GN-z11 slide must explicitly distinguish Hubble (2016) discovery from JWST spectroscopy."
        )

        # 3. WASP-39 b: Announcement date must be August 25, 2022 (not August 24)
        self.assertIn("wasp-39", lower_text)
        self.assertIn("august 25, 2022", lower_text)
        self.assertNotIn("august 24, 2022", lower_text)

        # 4. K2-18 b: Announcement date must be September 11, 2023
        self.assertIn("k2-18", lower_text)
        self.assertIn("september 11, 2023", lower_text)

        # 5. Outflow: Verified Herbig-Haro 211 (HH 211), zero hallucinated 'HH 469'
        self.assertNotIn("hh 469", lower_text)
        self.assertNotIn("hh-469", lower_text)

        # 6. JADES-GS-z14-0: Must be dated May 30, 2024 at z = 14.32
        self.assertIn("jades-gs-z14-0", lower_text)
        self.assertIn("may 30, 2024", lower_text)
        self.assertIn("14.32", lower_text)

        # 7. Exact Matching Canonical Sources: Must NOT use mismatched weic2416 or weic2404
        self.assertIn("https://science.nasa.gov/blogs/webb/2024/05/30/nasas-james-webb-space-telescope-finds-most-distant-known-galaxy/", all_links)
        self.assertNotIn("weic2416", "\n".join(all_links))
        self.assertIn("https://esawebb.org/news/weic2406/", all_links)
        self.assertNotIn("weic2404", "\n".join(all_links))

    def test_04_semantic_claim_to_source_verification_positive_and_negative(self):
        """Verify that HTTP 200 alone is rejected if the article discusses an unrelated scientific discovery."""
        from source_citation_resolver import verify_source_supports_claim

        # NEGATIVE TEST 1: weic2416 is HTTP 200, but discusses young star carbon chemistry, NOT galaxy JADES-GS-z14-0
        is_sup, err, meta = verify_source_supports_claim(
            url="https://esawebb.org/news/weic2416/",
            claim_topic="James Webb Space Telescope Major Discoveries",
            claim_text="JADES-GS-z14-0 spectroscopically confirmed as most distant galaxy at redshift z = 14.32",
            object_name="JADES-GS-z14-0"
        )
        self.assertFalse(is_sup, "Verification must REJECT weic2416 when cited for JADES-GS-z14-0")
        self.assertIn("unrelated discovery", err.lower())

        # NEGATIVE TEST 2: weic2404 is HTTP 200, but discusses supernova SN 1987A neutron star, NOT galaxy GN-z11
        is_sup, err, meta = verify_source_supports_claim(
            url="https://esawebb.org/news/weic2404/",
            claim_topic="James Webb Space Telescope Major Discoveries",
            claim_text="GN-z11 hosts an accreting supermassive black hole at redshift z = 10.6",
            object_name="GN-z11"
        )
        self.assertFalse(is_sup, "Verification must REJECT weic2404 when cited for GN-z11")
        self.assertIn("unrelated discovery", err.lower())

        # NEGATIVE TEST 3: Arbitrary topic mismatch (Solar system moons claim cited with WASP-39 exoplanet article)
        is_sup, err, meta = verify_source_supports_claim(
            url="https://science.nasa.gov/missions/webb/nasas-webb-detects-carbon-dioxide-in-exoplanet-atmosphere/",
            claim_topic="Solar System Planetary Architecture",
            claim_text="Jupiter confirmed moon counts and Galilean satellite orbital resonances",
            object_name="Jupiter Moons"
        )
        self.assertFalse(is_sup, "Verification must REJECT exoplanet source for Jupiter moons claim")
        self.assertTrue("irrelevant" in err.lower() or "not discuss" in err.lower())

        # POSITIVE TEST 1: Verified NASA blog for JADES-GS-z14-0
        is_sup, err, meta = verify_source_supports_claim(
            url="https://science.nasa.gov/blogs/webb/2024/05/30/nasas-james-webb-space-telescope-finds-most-distant-known-galaxy/",
            claim_topic="James Webb Space Telescope Major Discoveries",
            claim_text="JADES-GS-z14-0 spectroscopically confirmed as most distant galaxy at redshift z = 14.32",
            object_name="JADES-GS-z14-0"
        )
        self.assertTrue(is_sup, f"Expected JADES verification to succeed, got error: {err}")

        # POSITIVE TEST 2: Verified ESA weic2406 for GN-z11
        is_sup, err, meta = verify_source_supports_claim(
            url="https://esawebb.org/news/weic2406/",
            claim_topic="James Webb Space Telescope Major Discoveries",
            claim_text="GN-z11 hosts an accreting supermassive black hole at redshift z = 10.6",
            object_name="GN-z11"
        )
        self.assertTrue(is_sup, f"Expected GN-z11 verification to succeed, got error: {err}")

        # POSITIVE TEST 3: Arbitrary topic semantic corroboration
        is_sup, err, meta = verify_source_supports_claim(
            url="https://en.wikipedia.org/wiki/Geothermal_energy",
            claim_topic="Geothermal Energy",
            claim_text="Geothermal energy power plants utilize hydrothermal convection and binary cycles",
            object_name="Geothermal Energy Systems"
        )
        self.assertTrue(is_sup, f"Expected arbitrary topic verification to succeed, got error: {err}")

    def test_05_jwst_exact_long_browser_prompt_generation_and_clean_topic(self):
        """End-to-end regression: Verify exact multi-sentence browser prompt extracts clean topic and generates verified 3-slide PPTX."""
        long_prompt = (
            "Create a professional 3-slide PowerPoint about the James Webb Space Telescope's "
            "major scientific discoveries. Include actual discoveries, accurate announcement dates, "
            "meaningful explanations, and clickable official NASA/ESA source links on every slide. "
            "Use a clean, elegant layout."
        )
        parsed = parse_user_request(long_prompt)

        # 1. Assert Structured Intent
        self.assertEqual(parsed.action, "create")
        self.assertEqual(parsed.artifact_type, "pptx")
        self.assertEqual(parsed.target_slides, 3)
        expected_topic = "James Webb Space Telescope's Major Scientific Discoveries"
        self.assertEqual(parsed.topic, expected_topic)
        self.assertEqual(parsed.clean_title, expected_topic)
        self.assertNotIn("include actual discoveries", parsed.topic.lower())
        self.assertNotIn("use a clean", parsed.topic.lower())

        # 2. Generate presentation through dynamic engine
        from dynamic_pptx_engine import generate_presentation
        res = generate_presentation(
            user_id=self.user_id,
            topic=parsed.topic,
            num_slides=parsed.target_slides,
            message=long_prompt,
            output_filename="james_webb_space_telescope_browser_verified.pptx",
        )

        self.assertTrue(res["ok"], f"Generation failed: {res.get('error_message')}")
        self.assertTrue(res["verified"])
        self.assertEqual(res["slide_count"], 3)

        # 3. Inspect generated binary presentation
        pptx_path = res["path"]
        prs = Presentation(pptx_path)
        self.assertEqual(len(prs.slides), 3)

        full_extracted = []
        links_found = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if shape.has_text_frame:
                    full_extracted.append(shape.text_frame.text)
                    for p in shape.text_frame.paragraphs:
                        for r in p.runs:
                            if hasattr(r, "hyperlink") and r.hyperlink and r.hyperlink.address:
                                links_found.append(r.hyperlink.address)

        deck_text = "\n".join(full_extracted)
        # Ensure instructions did NOT leak into presentation slides as topic/title
        self.assertNotIn("Use a clean, elegant layout", deck_text)
        self.assertNotIn("clickable official NASA/ESA source links on every slide", deck_text)

        # Ensure required scientific discoveries and canonical links are present
        self.assertIn("JADES-GS-z14-0", deck_text)
        self.assertIn("GN-z11", deck_text)
        self.assertIn("WASP-39", deck_text)
        self.assertIn("K2-18", deck_text)
        self.assertIn("Herbig-Haro 211", deck_text)
        self.assertIn("SMACS 0723", deck_text)

        # Assert correct URLs
        self.assertIn("https://science.nasa.gov/blogs/webb/2024/05/30/nasas-james-webb-space-telescope-finds-most-distant-known-galaxy/", links_found)
        self.assertIn("https://esawebb.org/news/weic2406/", links_found)
        self.assertNotIn("weic2416", "\n".join(links_found))
        self.assertNotIn("weic2404", "\n".join(links_found))

    def test_06_coral_reef_bleaching_4slide_generation_and_verification(self):
        """Universal Research Acceptance Test: Generate and verify 4-slide presentation on Coral Reef Bleaching 2023–2025."""
        prompt = (
            "Create a 4-slide PowerPoint about the causes and global consequences of coral reef bleaching "
            "from 2023 to 2025. Include documented scientific findings, accurate dates, real NOAA or ICRI source links, "
            "and relevant visuals. Use a modern ocean-inspired design. Do not include generic business charts, "
            "fabricated statistics, or unrelated information."
        )
        parsed = parse_user_request(prompt)

        # 1. Assert Structured Intent
        self.assertEqual(parsed.artifact_type, "pptx")
        self.assertEqual(parsed.target_slides, 4)
        self.assertEqual(parsed.target_pages, 4)
        expected_topic = "Causes and Global Consequences of Coral Reef Bleaching from 2023 to 2025"
        self.assertEqual(parsed.topic, expected_topic)

        # 2. Generate presentation
        res = generate_presentation(
            user_id=self.user_id,
            topic=parsed.topic,
            num_slides=parsed.target_slides,
            message=prompt,
            output_filename="coral_reef_bleaching_2023_2025.pptx",
        )

        self.assertTrue(res["ok"], f"Generation failed: {res.get('error_message')}")
        self.assertTrue(res["verified"])
        self.assertEqual(res["slide_count"], 4)

        pptx_path = res["path"]
        self.assertTrue(os.path.exists(pptx_path))

        # 3. Content Verification Gate
        vr = cvg.verify_pptx_content(pptx_path, parsed.topic, 4, message=prompt)
        self.assertTrue(vr.is_valid, f"Verification gate failed: {vr.error_message}")

        # 4. Slide-by-slide deep inspection
        prs = Presentation(pptx_path)
        self.assertEqual(len(prs.slides), 4)

        all_text = []
        all_links = []
        for s_idx, slide in enumerate(prs.slides):
            s_chunks = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    s_chunks.append(shape.text_frame.text)
                    for p in shape.text_frame.paragraphs:
                        for r in p.runs:
                            if hasattr(r, "hyperlink") and r.hyperlink and r.hyperlink.address:
                                all_links.append(r.hyperlink.address)
            st = "\n".join(s_chunks)
            all_text.append(st)

            # Minimum content density
            self.assertGreaterEqual(len(st.strip()), 120, f"Slide {s_idx + 1} has insufficient content")
            # Explicit dates
            self.assertTrue(
                any(yr in st for yr in ("2023", "2024", "2025", "2026")),
                f"Slide {s_idx + 1} lacks explicit observation/announcement year"
            )
            # Official source link present
            self.assertTrue(
                any(d in st.lower() or any(d in l.lower() for l in all_links) for d in ("noaa", "icri", "coralreefwatch", "wikipedia")),
                f"Slide {s_idx + 1} lacks official authoritative source link"
            )

        full_deck = "\n".join(all_text)
        # Ensure zero generic business filler or corporate governance
        self.assertNotIn("domain adoption", full_deck.lower())
        self.assertNotIn("implementation velocity", full_deck.lower())
        self.assertNotIn("operational resilience", full_deck.lower())

        # Ensure official NOAA and ICRI canonical sources are present
        self.assertTrue(
            any("noaa.gov" in link or "icriforum.org" in link or "coralreefwatch" in link for link in all_links),
            f"Presentation must embed verified NOAA or ICRI hyperlinks: {all_links}"
        )

        # Ensure 84% claim is contextualized to heat stress exposure and NOT labeled as "Bleached Corals"
        if "84%" in full_deck:
            self.assertTrue(
                any(k in full_deck.lower() for k in ("heat stress", "exposed", "impacted", "bleaching-level")),
                "84% statistic must correctly state reef area exposed to bleaching heat stress"
            )
            self.assertNotIn("bleached corals: 84%", full_deck.lower())

        # Ensure no ungrounded economic statistics ($1.5 billion)
        self.assertNotIn("$1.5 billion", full_deck)
        self.assertNotIn("1.5 billion annually", full_deck.lower())

        # Ensure no website update date is labeled as announcement date (June 2, 2026)
        self.assertNotIn("june 2, 2026", full_deck.lower())

        # Ensure embedded visual elements exist (pictures and charts)
        from pptx.enum.shapes import MSO_SHAPE_TYPE
        pictures = sum(1 for s in prs.slides for shp in s.shapes if shp.shape_type == MSO_SHAPE_TYPE.PICTURE)
        charts = sum(1 for s in prs.slides for shp in s.shapes if getattr(shp, "has_chart", False))
        self.assertGreater(pictures + charts, 0, "Presentation must contain embedded pictures or charts when visuals requested")
        self.assertGreaterEqual(pictures, 1, "Must contain at least 1 embedded high-resolution scientific diagram")
        self.assertGreaterEqual(charts, 1, "Must contain at least 1 native embedded chart")

        # Ensure layout variety (not all identical repetitive cards)
        unique_sigs = set(
            (len(s.shapes), any(shp.shape_type == MSO_SHAPE_TYPE.PICTURE for shp in s.shapes), any(getattr(shp, "has_chart", False) for shp in s.shapes))
            for s in prs.slides
        )
        self.assertGreaterEqual(len(unique_sigs), 2, "Presentation must utilize varied, context-specific slide layouts")

    def test_07_distinguish_url_error_types(self):
        """Verify that URL validation accurately distinguishes 404, 403, and timeouts."""
        from source_citation_resolver import validate_source_url, verify_source_supports_claim

        # 1. 404 Missing Page
        ok, code, final_url, err = validate_source_url("https://www.noaa.gov/non-existent-fabricated-page-slug-404")
        self.assertFalse(ok)
        self.assertEqual(code, 404)
        self.assertIn("Missing Page (HTTP 404", err)

        # 2. Mismatch Verification: 84% claim falsely claimed as 84% mortality
        is_sup, err_msg, meta = verify_source_supports_claim(
            url="https://icriforum.org/4gbe-2025/",
            claim_topic="Causes and Global Consequences of Coral Reef Bleaching from 2023 to 2025",
            claim_text="Confirmed 84% mortality of all coral reefs globally, all corals died",
            object_name="Global Reef Mortality"
        )
        self.assertFalse(is_sup)
        self.assertIn("heat stress", err_msg.lower())

    def test_08_reject_false_bleached_corals_and_unsupported_economic_stats(self):
        """Verify that the verification gate rejects false 'Bleached Corals: 84%' and ungrounded $1.5B claims."""
        from source_citation_resolver import verify_source_supports_claim

        # Mismatch: Bleached Corals: 84%
        is_sup, err_msg, meta = verify_source_supports_claim(
            url="https://icriforum.org/4gbe-2025/",
            claim_topic="Coral Reef Bleaching",
            claim_text="Bleached Corals: 84% of Global Reef Area | Stressors: High Temp",
            object_name="Bleached Corals"
        )
        self.assertFalse(is_sup)
        self.assertIn("heat stress", err_msg.lower())

        # Mismatch: Unsupported $1.5 billion dollar figure
        is_sup2, err_msg2, meta2 = verify_source_supports_claim(
            url="https://icriforum.org/4gbe-2025/",
            claim_topic="Coral Reef Bleaching",
            claim_text="Estimated $1.5 billion annually in economic loss across reef nations",
            object_name="Economic Loss"
        )
        self.assertFalse(is_sup2)
        self.assertIn("dollar", err_msg2.lower())


if __name__ == "__main__":
    unittest.main()

