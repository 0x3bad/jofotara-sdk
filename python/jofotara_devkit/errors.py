"""Human-friendly guidance; identifiers LOCAL_* are simulator-only."""
ERRORS = {
    "LOCAL_VALIDATION": ("Check the reported XML path and recalculate amounts.", "راجع مسار الحقل المذكور وأعد حساب المجاميع."),
    "LOCAL_DUPLICATE_CHANGED": ("Same ID and UUID but XML differs. Reconcile; do not overwrite.", "المعرّف نفسه لكن محتوى الفاتورة مختلف. راجعها ولا تستبدل السجل."),
    "LOCAL_ORIGINAL_NOT_FOUND": ("Load original invoice in this simulator before a return.", "أرسل الفاتورة الأصلية للمحاكي قبل الإرجاع."),
    "LOCAL_RETURN_EXCEEDS": ("Check previous returns and remaining value.", "راجع الإرجاعات السابقة والقيمة المتبقية."),
    "LOCAL_CAPACITY": ("Restart the simulator or reduce the test dataset.", "أعد تشغيل المحاكي أو قلل حجم بيانات الاختبار."),
 "LOCAL_AUTH": ("Use the dummy simulator credentials only.", "استخدم مفاتيح المحاكاة الوهمية فقط."),
    "NOT_SUBMITTED": ("Review official response errors before correcting the invoice.", "راجع أخطاء الاستجابة الرسمية قبل تصحيح الفاتورة."),
    "ALREADY_SUBMITTED": ("Reconcile the existing invoice; retain its identifiers.", "تحقق من الفاتورة المسجلة واحتفظ بمعرفاتها."),
}
def explain(code: str, message: str = ""):
    if code in ERRORS: en,ar=ERRORS[code]
    else:
        msg=message.lower()
        patterns=[
          ("general tax percentage must be zero","Check that zero-rate category and percent match the local profile.","راجع تصنيف الضريبة ونسبة الصفر حسب نوع الفاتورة."),
          ("buyertaxnumber","Verify the buyer tax number and any applicable exemption in the official portal.","تحقق من الرقم الضريبي للمشتري والإعفاء المطبق لدى دائرة الضريبة."),
          ("total","Recalculate line and header totals.","أعد حساب مجاميع السطور والفاتورة."),
          ("bayer name","Check buyer name and transaction type.","راجع اسم المشتري وطريقة الدفع."),
          ("postal code","Check postal code length and numeric format.","راجع طول الرمز البريدي وصيغته الرقمية."),
          ("minification","Check the opening Invoice tag and namespaces.","راجع وسم Invoice الأول وتعريفات نطاق XML."),
          ("unique","Check for duplicate line IDs and invoice identifiers.","راجع تكرار معرفات السطر والفاتورة."),
        ]
        en,ar="Review the original response and current ISTD technical guide.","راجع نص الاستجابة والدليل التقني الرسمي الحالي."
        for pattern,e,a in patterns:
            if pattern in msg: en,ar=e,a; break
    return {"code":code,"guidance_en":en,"guidance_ar":ar,"official":False}
