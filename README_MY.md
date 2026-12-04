# LAY MYO TECHNOLOGY

**မူပိုင်ခွင့် (c) 2026 LAY MYO။ မူပိုင်ခွင့်အားလုံးကို ထိန်းသိမ်းထားသည်။**

LM LANGUAGE သည် မူပိုင်ခွင့်ဖြင့် ကာကွယ်ထားသော စီမံကိန်းတစ်ခုဖြစ်သည်။ မူပိုင်ခွင့်ပိုင်ရှင်ထံမှ ကြိုတင်ရေးသားထားသော ခွင့်ပြုချက်မရှိဘဲ ၎င်း၏ မူရင်းပစ္စည်းများကို ကူးယူခြင်း၊ ပြင်ဆင်ခြင်း၊ ဖြန့်ဝေခြင်း သို့မဟုတ် စီးပွားဖြစ်အသုံးပြုခြင်းကို ခွင့်မပြုပါ။

တတိယအဖွဲ့အစည်းများ၏ ပစ္စည်းများသည် သက်ဆိုင်ရာ မူရင်းလိုင်စင်စည်းကမ်းများအတိုင်းသာ အကျုံးဝင်သည်။

## LM LANGUAGE 0.2

**ဘာသာစကားမျိုးစုံဖြင့် အသုံးပြုနိုင်သော Programming Language Interpreter**

LM LANGUAGE သည် LAY MYO TECHNOLOGY မှ တည်ဆောက်နေသော Python အခြေခံ Interpreter တစ်ခုဖြစ်သည်။ လူသုံးဘာသာစကားများဖြင့် Programming ရေးသားနိုင်စေရန် ရည်ရွယ်ထားသည်။

**လက်ရှိထောက်ပံ့ထားသော ဘာသာစကားများ:** မြန်မာနှင့် အင်္ဂလိပ်။

## အင်္ဂါရပ်များ

- မြန်မာနှင့် အင်္ဂလိပ် Syntax နှင့် ကိန်းဂဏန်းရေးသားမှုများကို ထောက်ပံ့ခြင်း
- Variables၊ Data Types၊ Output နှင့် User Input
- သင်္ချာဆိုင်ရာ လုပ်ဆောင်ချက်များနှင့် `if` / `else` အခြေအနေစစ်ဆေးမှုများ
- Nested Structures အပါအဝင် Loop များ
- အသုံးပြုသူကိုယ်တိုင် Function များ သတ်မှတ်ရေးသားနိုင်ခြင်းနှင့် Return Values
- Lists၊ Tuples နှင့် Dictionaries
- ဖိုင်ဖတ်ခြင်း၊ ဖိုင်ရေးခြင်းနှင့် Error Reporting
- Standard Library ၆ ခု
- Execution၊ Recursion၊ File Reads နှင့် Data Structures များအတွက် Resource Limits
- Local နှင့် Online Package Management
- Package Publishing နှင့် SHA-256 Package File Integrity စစ်ဆေးမှု

## လိုအပ်ချက်များ

- Python 3
- လက်ရှိတွင် ပြင်ပ Python Packages များ ထပ်မံတပ်ဆင်ရန် မလိုအပ်ပါ။

## စတင်အသုံးပြုနည်း

Repository ကို Clone လုပ်ပါ။

```bash
git clone https://github.com/laychin45-alt/LAY-MYO.git
cd LAY-MYO
```

မြန်မာဘာသာ Syntax ဖြင့် အသုံးပြုရန် -

```bash
python tk.py
```

အင်္ဂလိပ်ဘာသာ Syntax ဖြင့် အသုံးပြုရန် -

```bash
python tk.py --lang en
```

Source File တစ်ခုကို လုပ်ဆောင်ရန် -

```bash
python tk.py your_file.tk
```

## Project ဖွဲ့စည်းပုံ

```text
LAY-MYO/
├── tk.py
├── language_loader.py
├── lm_pm.py
├── lm_online.py
├── lm_publish.py
├── run_tests.py
├── core/       # Registry၊ Localization၊ Resource နှင့် Data Guards
├── languages/  # မြန်မာနှင့် အင်္ဂလိပ် Language Packs
├── stdlib/     # Built-in Standard Libraries
├── registry/   # Online Package Index နှင့် Packages
└── docs/       # Developer နှင့် Package Guides
```

Automated Test ဖိုင်များကို လက်ရှိတွင် Project Root အတွင်း ထားရှိထားသည်။

## Standard Libraries

| Library | လုပ်ဆောင်ချက် |
|---|---|
| `math` | သင်္ချာဆိုင်ရာ လုပ်ဆောင်ချက်များ |
| `string` | စာသားများကို စီမံပြုပြင်ခြင်း |
| `list` | List များကို စီမံခြင်း |
| `dict` | Dictionary များကို စီမံခြင်း |
| `file` | ဖိုင်များကို စီမံခြင်း |
| `system` | အခြေခံ System အချက်အလက်နှင့် လုပ်ဆောင်ချက်များ |

အသေးစိတ်ကို [Developer Guide](docs/LM_LANGUAGE_GUIDE.md) တွင် လေ့လာနိုင်သည်။

## Resource Management

Interpreter တွင် FREE Resource Profile ပါဝင်ပြီး အောက်ပါအရာများအတွက် ကန့်သတ်ချက်များ သတ်မှတ်ထားသည်။

- Instruction Execution
- Function Recursion
- File Size
- စုစုပေါင်း File Read ပမာဏ
- Collection Size
- String Length
- Logical Data Usage

ဤကန့်သတ်ချက်များသည် Resource အသုံးပြုမှုကို ထိန်းချုပ်ရန် အထောက်အကူပြုသည်။ သို့သော် ၎င်းတို့သည် Operating System အဆင့် Sandbox အပြည့်အစုံ မဟုတ်သကဲ့သို့ CPU သို့မဟုတ် RAM အသုံးပြုမှုကိုလည်း အပြည့်အဝ သီးခြားကန့်သတ်ပေးနိုင်ခြင်း မရှိပါ။

## Package Manager

Online Package များကို ရှာဖွေရန် -

```bash
python lm_pm.py search
```

Online Package တစ်ခုကို Install လုပ်ရန် -

```bash
python lm_pm.py install-online hello-world
```

Local Package Folder မှ Install လုပ်ရန် -

```bash
python lm_pm.py install path/to/package
```

Install လုပ်ထားသော Package များကို ကြည့်ရှုခြင်း၊ အသေးစိတ်စစ်ဆေးခြင်းနှင့် ဖယ်ရှားခြင်း -

```bash
python lm_pm.py list
python lm_pm.py info hello-world
python lm_pm.py remove hello-world
```

Install လုပ်ထားသော Package များကို `~/.lm/packages/` အတွင်း သိမ်းဆည်းထားသည်။

Online Manager သည် LAY MYO TECHNOLOGY ၏ GitHub Registry မှ Package များကို Download လုပ်ပြီး Download Destination များကို စစ်ဆေးကာ Registry ထဲရှိ SHA-256 Hash များနှင့် ကိုက်ညီမှုကို စစ်ဆေးပေးသည်။

Hash Verification သည် Registry Metadata နှင့် ဖိုင်အချက်အလက်များ ကိုက်ညီမှုကိုသာ စစ်ဆေးပေးခြင်းဖြစ်သည်။ Digital Publisher Signature မဟုတ်သကဲ့သို့ Package တစ်ခုသည် လုံခြုံကြောင်း အာမခံပေးခြင်းလည်း မဟုတ်ပါ။

လမ်းညွှန်များ -

- [Package Installation Guide](docs/LM_PACKAGE_INSTALLATION_GUIDE.md)
- [Package Publishing Guide](docs/LM_PACKAGE_PUBLISHING_GUIDE.md)

## Testing

Automated Tests များကို လုပ်ဆောင်ရန် -

```bash
python run_tests.py
```

Test Runner သည် စုစုပေါင်း Test Entries ၂၂ ခုကို လုပ်ဆောင်သည်။

- အခြေခံ Interpreter Tests ၃ ခု
- Nested Block Regression Tests ၁၁ ခု
- Parser Error Tests ၃ ခု
- Language၊ Security၊ Memory နှင့် Resource ဆိုင်ရာ အခြား Test Suites ၅ ခု

Test များ အောင်မြင်ခြင်းသည် Project တစ်ခုလုံး မှန်ကန်ကြောင်း သို့မဟုတ် Production အသုံးပြုရန် အဆင်သင့်ဖြစ်ကြောင်း သက်သေပြခြင်း မဟုတ်ပါ။

## Documentation

- Developer Guide — `docs/LM_LANGUAGE_GUIDE.md`
- Package Installation Guide — `docs/LM_PACKAGE_INSTALLATION_GUIDE.md`
- Package Publishing Guide — `docs/LM_PACKAGE_PUBLISHING_GUIDE.md`
- Project Architecture (မြန်မာ) — `PROJECT_ARCHITECTURE_MY.md`

## Project အခြေအနေ

LM LANGUAGE 0.2 သည် လက်ရှိတွင် အစောပိုင်းအဆင့် Interpreter Prototype တစ်ခုဖြစ်ပြီး Production အသုံးပြုရန် အဆင်သင့်ဖြစ်သော Compiler သို့မဟုတ် Programming Language Ecosystem အပြည့်အစုံ မဟုတ်သေးပါ။

Development၊ Compatibility Testing၊ Documentation နှင့် Security Review များကို ဆက်လက်လုပ်ဆောင်နေသည်။

## အနာဂတ် ရည်မှန်းချက်

LAY MYO TECHNOLOGY သည် ဘာသာစကားမျိုးစုံကို ပိုမိုထောက်ပံ့နိုင်ရန်၊ Interpreter နှင့် Runtime ကို တိုးတက်စေရန်၊ Tools နှင့် Libraries များ တည်ဆောက်ရန်၊ Package Management ကို ပိုမိုအားကောင်းစေရန်နှင့် Offline/Online အသုံးပြုမှုများကို ပိုမိုကောင်းမွန်စေရန် ရည်ရွယ်ထားသည်။

အနာဂတ်တွင် AI Integration ကို လေ့လာတိုးချဲ့ရန်နှင့် နိုင်ငံတကာ Developer Ecosystem တစ်ခု တည်ဆောက်ရန်လည်း ရည်မှန်းထားသည်။

---

**LAY MYO TECHNOLOGY**

*နည်းပညာကို တစ်ဆင့်ချင်း တည်ဆောက်ခြင်း။*

GitHub: https://github.com/laychin45-alt/LAY-MYO
