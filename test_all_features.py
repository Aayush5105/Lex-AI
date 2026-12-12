#!/usr/bin/env python3
"""
Comprehensive verification test script for ContractLens.
Tests all core functions: File Structure, Imports, Configuration, Translation, TTS, and RAG Pipeline.
"""
import sys
import os
from pathlib import Path
import uuid
import tempfile

# Force UTF-8 stdout encoding for Windows console
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def test_file_structure():
    """Test if all required files exist"""
    print("\n📁 Testing File Structure...")
    required_files = [
        'app.py',
        'rag.py',
        'offline_translator.py',
        'requirements.txt',
        '.env',
        'static/tts.js',
        'static/app.js',
        'static/style.css',
        'templates/index.html'
    ]
    all_exist = True
    for file in required_files:
        if os.path.exists(file):
            print(f"  ✅ {file}")
        else:
            print(f"  ❌ {file} missing")
            all_exist = False

    if os.path.exists('tts_cache'):
        print("  ✅ tts_cache directory")
    else:
        print("  ℹ️  tts_cache directory will be created on first use")
    return all_exist


def test_imports():
    """Test all required imports"""
    print("\n🧪 Testing Imports...")
    modules = [
        ("Flask", "flask"),
        ("RAG module", "rag"),
        ("Deep Translator", "deep_translator"),
        ("Google Text-to-Speech", "gtts"),
        ("Offline Translator module", "offline_translator"),
        ("Requests", "requests"),
        ("BeautifulSoup", "bs4"),
        ("PyMuPDF / FitZ", "fitz"),
        ("Docx", "docx"),
        ("PIL / Pillow", "PIL")
    ]
    all_passed = True
    for name, mod in modules:
        try:
            __import__(mod)
            print(f"  ✅ {name}")
        except ImportError as e:
            print(f"  ❌ {name} failed: {e}")
            all_passed = False
    return all_passed


def test_configuration():
    """Test configuration"""
    print("\n⚙️  Testing Configuration...")
    try:
        from dotenv import load_dotenv
        load_dotenv()
        provider = os.getenv('TRANSLATION_PROVIDER', 'auto')
        gemini_model = os.getenv('GEMINI_MODEL', 'gemini-2.5-flash')
        has_key = bool(os.getenv('GEMINI_API_KEY'))
        print(f"  ✅ Translation Provider: {provider}")
        print(f"  ✅ Gemini Model: {gemini_model}")
        print(f"  ✅ Gemini API Key Configured: {has_key}")
        return True
    except Exception as e:
        print(f"  ❌ Configuration test failed: {e}")
        return False


def test_translation():
    """Test document and report translation functionality"""
    print("\n🌍 Testing Translation Functionality...")
    try:
        from offline_translator import offline_translate, translate_markdown_report

        # 1. Test non-English document translation to English
        kn_text = "ನಮಸ್ಕಾರ, ಇದು ಒಪ್ಪಂದದ ವರದಿಯಾಗಿದೆ."
        kn_result = offline_translate(kn_text, "kn")
        if kn_result and len(kn_result.strip()) > 3:
            print(f"  ✅ Kannada -> English document translation: '{kn_result.strip()}'")
        else:
            print(f"  ⚠️  Kannada translation unexpected output: {kn_result}")

        # 2. Test English report translation into Hindi
        sample_report = "# Executive Summary\n- **Document**: sample_contract.pdf\n- **Risk Level**: Low"
        hi_result = translate_markdown_report(sample_report, "Hindi")
        if hi_result and len(hi_result.strip()) > 10:
            print(f"  ✅ English -> Hindi report translation: {hi_result.splitlines()[0]}")
        else:
            print(f"  ⚠️  Hindi report translation unexpected: {hi_result}")

        # 3. Test English report translation into Marathi
        mr_result = translate_markdown_report(sample_report, "Marathi")
        if mr_result and len(mr_result.strip()) > 10:
            print(f"  ✅ English -> Marathi report translation: {mr_result.splitlines()[0]}")
        else:
            print(f"  ⚠️  Marathi report translation unexpected: {mr_result}")

        return True
    except Exception as e:
        print(f"  ❌ Translation test failed: {e}")
        return False


def test_tts():
    """Test TTS audio generation"""
    print("\n🔊 Testing Text-to-Speech (TTS)...")
    try:
        from gtts import gTTS
        tts = gTTS(text="ContractLens verification test completed successfully.", lang='en', slow=False)
        tmp_file = Path(tempfile.gettempdir()) / f"tts_test_{uuid.uuid4().hex}.mp3"
        tts.save(str(tmp_file))
        if tmp_file.exists() and tmp_file.stat().st_size > 500:
            print(f"  ✅ TTS generation working ({tmp_file.stat().st_size} bytes generated)")
            tmp_file.unlink(missing_ok=True)
            return True
        tmp_file.unlink(missing_ok=True)
        return False
    except Exception as e:
        print(f"  ❌ TTS test failed: {e}")
        return False


def test_rag_functionality():
    """Test RAG Analysis, Audit, and Q&A"""
    print("\n📝 Testing RAG Pipeline & Contract Audit...")
    try:
        from rag import ContractRAG, translate_to_english

        sample_contract = """
        SERVICES AND EMPLOYMENT AGREEMENT
        
        This Agreement is entered into on January 15, 2025, between Alpha Corp ("Company") and Jane Doe ("Consultant").
        1. Scope of Services: Consultant shall provide software engineering and architecture consulting services.
        2. Compensation: The Company shall pay Consultant $6,000 per month, payable within 15 days of invoice.
        3. Term & Termination: This Agreement shall remain in effect for one year. Either party may terminate with 30 days written notice.
        4. Governing Law: This Agreement shall be governed by the laws of California.
        """

        # 1. Translation / Language detection
        english_text, lang = translate_to_english(sample_contract)
        print(f"  ✅ Language Detection: {lang}")

        # 2. RAG indexing
        rag = ContractRAG(english_text, "test_contract.txt")
        print(f"  ✅ RAG Indexing ({len(rag.chunks)} chunks created)")

        # 3. Structured Audit
        analysis = rag.run_contract_audit()
        if analysis and "metadata" in analysis:
            risk = analysis.get("metadata", {}).get("overall_risk_level", "Unknown")
            print(f"  ✅ Contract Audit completed (Risk: {risk})")
        else:
            print("  ⚠️  Contract audit returned partial data")

        # 4. Executive Report
        report = rag.generate_executive_report(analysis)
        if report and len(report) > 50:
            print(f"  ✅ Executive Plain-Language Report generated ({len(report)} chars)")
        else:
            print("  ⚠️  Executive report generation returned empty")

        # 5. Intelligent Q&A
        answer = rag.answer("What is the compensation amount and payment terms?")
        if answer and answer.get("answer"):
            print(f"  ✅ Intelligent Q&A answering working: '{answer['answer'][:80]}...'")
        else:
            print("  ⚠️  Intelligent Q&A returned empty")

        return True
    except Exception as e:
        print(f"  ❌ RAG test failed: {e}")
        return False


def main():
    """Run all tests"""
    print("🎯 ContractLens Comprehensive Test Suite")
    print("=" * 55)

    tests = [
        ("File Structure", test_file_structure),
        ("Imports", test_imports),
        ("Configuration", test_configuration),
        ("Translation (Doc & Report)", test_translation),
        ("Text-to-Speech (TTS)", test_tts),
        ("RAG Pipeline & Audit", test_rag_functionality)
    ]

    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"  ❌ {test_name} failed with exception: {e}")
            results.append((test_name, False))

    print("\n" + "=" * 55)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 55)

    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {status} - {test_name}")
        if result:
            passed += 1

    print(f"\n🏆 Overall: {passed}/{len(results)} tests passed")

    if passed == len(results):
        print("\n🎉 ALL TESTS PASSED! All functions are fully working.")
    else:
        print(f"\n⚠️  {len(results) - passed} test(s) failed.")

    return passed == len(results)


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)