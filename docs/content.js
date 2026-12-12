// =====================================================================
//  ناڤەڕۆکا سایتی — تنێ ڤی فایلی دەستکاری بکە
// ---------------------------------------------------------------------
//  • هەر کلیپەک یان کتێبەک د ناڤبەرا { و } دا یە و ب کۆمایەکێ , ب دوماهی دهێت.
//  • نڤیسین هەمی د ناڤبەرا دوو " " دا بن.
//  • یێن نوو ل سەری زێدە بکە، دا ل سەری سایتی دیار ببن.
//  • ئەوێن  example: true  نموونەنە — دەمێ تو یێن خۆ زێدە دکەی، وان ژێببە.
// =====================================================================

window.SITE = {
  name: "پاوان",
  nameLatin: "Pawan",
  tagline: "دەرس و کلیپێن شەرعی و کتێبێن ئیسلامی ب زمانێ کوردی",

  // ناڤ و دەربارەی سەیدای (ئەگەر ڤالا بیت، نایێتە نیشاندان)
  seyda: {
    name: "",
    bio: "",
    photo: "" // نموونە: "assets/seyda.jpg"
  },

  about:
    "ئەڤ سایتە جهەکە بۆ بەلاڤکرنا زانینا شەرعی ب زمانێ کوردی. ل ڤێرێ دێ دەرس و کلیپێن سەیدای و کتێبێن ئیسلامی ب شێوێ PDF بینی، هەمی ب بێ بەرامبەر. داخوازا مە ژ خودێ ئەوە کو ئەڤ کارە ب مفا بیت و د تەرازییا خێرێن مە دا بیت.",

  // لینکێن تۆڕێن جڤاکی (ئەوێن ڤالا نایێنە نیشاندان)
  social: {
    youtube: "https://www.youtube.com/@PawanGrop",
    telegram: "",
    tiktok: "",
    instagram: "",
    facebook: "",
    whatsapp: "" // نموونە: "https://wa.me/9647500000000"
  }
};

// =====================================================================
//  کلیپ
//  هەمی کلیپێن کەنالێ مە ل یوتیوبێ (youtube.com/@PawanGrop) ب خۆ ل سەر سایتی دیار دبن، ل دویڤ کلیپێن ڤێرێ.
//  ل ڤێرێ تنێ کلیپێن دی زێدە بکە (ژ تیکتۆک، ئینستاگرام، یان MP4):
//  video: لینکێ یوتیوب، یوتیوب شۆرتس، تیکتۆک، ئینستاگرام
//         یان کلیپەکێ MP4 کو تە د پەڕگەها videos دا دانایە، وەک "videos/dars1.mp4"
// =====================================================================
window.CLIPS = [
  // { title: "ناڤێ کلیپی", category: "تەفسیر", video: "https://youtu.be/XXXXXXXXXXX", date: "2026-11-30", duration: "08:15", description: "" },
];

// =====================================================================
//  کتێب (PDF)
//  file: PDF ێ بخە د پەڕگەها books دا و ناڤێ وی ل ڤێرێ بنڤیسە، وەک "books/tafsir.pdf"
//        (ناڤێ فایلی ب پیتێن ئینگلیزی و بێ ڤالاهی بیت)
//        یان لینکەکێ Google Drive ئەگەر فایل ژ 25MB مەزنتر بیت
//  cover: وێنەیێ بەرگی (نەچارە نینە — ئەگەر نەبیت، بەرگەکێ جوان ب خۆ دروست دبیت)
// =====================================================================
window.BOOKS = [
  // { title: "ناڤێ کتێبێ", author: "ناڤێ نڤیسەری", category: "تەفسیر", file: "books/name.pdf", pages: 120, cover: "" },

  { title: "ثلاثة الأصول وأدلتها", author: "محمد بن عبد الوهاب", category: "عەقیدە", file: "books/thalathat-al-usul.pdf", pages: 12, cover: "books/thalathat-al-usul.jpg" },
  { title: "شروڤەکرنا کتێبا الأصول الثلاثة", author: "ملا جلیل صادق باخورنیفی", category: "عەقیدە", file: "books/sharh-al-usul-al-thalatha.pdf", pages: 70 },
  { title: "القواعد الأربع", author: "محمد بن عبد الوهاب", category: "عەقیدە", file: "books/al-qawaid-al-arba.pdf", pages: 9 },
  { title: "كتاب التوحيد", author: "محمد بن عبد الوهاب", category: "عەقیدە", file: "books/kitab-al-tawhid.pdf", pages: 168, cover: "books/kitab-al-tawhid.jpg" },
  { title: "مسائل كتاب التوحيد", author: "محمد بن عبد الوهاب", category: "عەقیدە", file: "books/masail-kitab-al-tawhid.pdf", pages: 41 },
  { title: "٢٠٠ سؤال وجواب في العقيدة", author: "حافظ بن أحمد الحكمي", category: "عەقیدە", file: "books/200-sual-fi-al-aqida.pdf", pages: 224 },
  { title: "مختصر أبي شجاع", author: "أبو شجاع الأصفهاني", category: "فقە", file: "books/mukhtasar-abi-shuja.pdf", pages: 180, cover: "books/mukhtasar-abi-shuja.jpg" },
  { title: "شەرتێن نڤێژێ و رۆکنێن وێ و واجبێن وێ", author: "عبد المحسن العباد", category: "فقە", file: "books/shurut-al-salat.pdf", pages: 10, cover: "books/shurut-al-salat.jpg", description: "شرح شروط الصلاة وأركانها وواجباتها – بەرهەڤکرن: زیاد احمد" },
  { title: "عمدة الأحكام من كلام خير الأنام", author: "عبد الغني المقدسي", category: "حەدیس", file: "books/umdat-al-ahkam.pdf", pages: 123, cover: "books/umdat-al-ahkam.jpg" },
  { title: "ذم قسوة القلب", author: "ابن رجب الحنبلي", category: "تەزکیە", file: "books/dhamm-qaswat-al-qalb.pdf", pages: 8 }
];
