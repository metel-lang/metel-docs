---
sidebar_position: 3
---

# Imports and Exports

## Imports

`import` [loads the referenced module file](#spec.modules.imports.legality-4) and declares which names from it are in scope for the current module:

```metel
// src/main.mtl
import parser::*;
import root::lexer::Token as Tok;

fun main() -> i64 {
    let ast := Ast(token = Token(value = 1));
    let tok: Tok := dbg(Tok(value = 2));
    return ast.token.value + tok.value + parse(ast.token);
}

// src/parser.mtl
export ast::Ast;
export ast::parse;
export lexer::Token;

// src/parser/ast.mtl
import super::lexer::Token;
pub struct Ast { pub token: Token }
pub fun parse(token: Token) -> i64 { token.value }

// src/lexer.mtl
pub struct Token { pub value: i64 }
```

`import parser::*;` brings in `Ast`, `parse`, and the re-exported `Token` all at
once; `Tok` — an alias for that same `Token`, reached via a second,
`root`-qualified import — works as both a type annotation and a struct
constructor, and unifies with the un-aliased name since both name the same
declaration.

Import forms:

| Form | Effect |
|---|---|
| `import path::Name;` | imports `Name` |
| `import path::Name as Alias;` | imports `Name` under `Alias` |
| `import path::{A, B, C};` | imports multiple names from one path |
| `import path::{A as X, B};` | imports with per-item aliases |
| `import path::*;` | imports all public names from the module |
| `import path::module;` | imports `module` as a module handle; `module::item` is then valid |

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.modules.imports.legality-1}

A module may use its own declarations and public declarations brought into scope by an
import. Loading another module alone does not make that module's names available.

<!-- rfc.py:last_reviewed 3d9013f1b03e7f71531bb48fbc486ac02e52b015 text=21342d4d3776 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0031](../../../rfcs/4-implemented/rfc-0031-topological-typechecker.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (2)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDAzIiwiY29sIjpudWxsLCJjb250YWlucyI6InVua25vd24gc3RydWN0IGBQYWNrZXRgIiwibGluZSI6bnVsbCwic3RhdHVzIjoidHlwZWNoZWNrX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoibWFpbi5tdGwiLCJzb3VyY2UiOiJpbXBvcnQgbW9kZWw6OkVtcHR5UGFja2V0O1xuXG5mdW4gdGFrZSh2YWx1ZTogRW1wdHlQYWNrZXQpIC0+IGk2NCB7IHZhbHVlLmlkIH1cbmZ1biBtYWluKCkge1xuICAgIGxldCBmb3JiaWRkZW4gOj0gUGFja2V0KGlkID0gNywgZGF0YSA9IC57fSk7IC8vIEVSUk9SW1QwMDAzXVxufVxuIn0seyJuYW1lIjoibW9kZWwubXRsIiwic291cmNlIjoicHViIHN0cnVjdCBQYWNrZXQ8Uj4geyBwdWIgaWQ6IGk2NCwgcHViIGRhdGE6IC57IC4uUiB9IH1cbnB1YiB0eXBlIEVtcHR5UGFja2V0IDo9IFBhY2tldDwue30+O1xuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9tb2R1bGVfc2VtYW50aWNzL2FsaWFzX3Joc19jb25zdHJ1Y3Rvcl9ub3RfaW1wb3J0ZWQiLCJuYW1lIjoiYWxpYXNfcmhzX2NvbnN0cnVjdG9yX25vdF9pbXBvcnRlZCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Im1haW4ubXRsIiwic291cmNlIjoiaW1wb3J0IGhlbHBlcjo6YW5zd2VyO1xuZnVuIG1haW4oKSAtPiBpNjQgeyByZXR1cm4gYW5zd2VyKCk7IH1cbiJ9LHsibmFtZSI6ImhlbHBlci5tdGwiLCJzb3VyY2UiOiJwdWIgZnVuIGFuc3dlcigpIC0+IGk2NCB7IHJldHVybiA3OyB9XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL21vZHVsZV9zZW1hbnRpY3MvZXhwbGljaXRfbmFtZWRfaW1wb3J0X2Z1bmN0aW9uX2NhbGwiLCJuYW1lIjoiZXhwbGljaXRfbmFtZWRfaW1wb3J0X2Z1bmN0aW9uX2NhbGwifQ=="></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.modules.imports.legality-2}

An aliased import binds only its alias locally. The alias may be used wherever the
imported declaration's kind permits, including as a value, type, or constructor.

<!-- rfc.py:last_reviewed 3d9013f1b03e7f71531bb48fbc486ac02e52b015 text=2dcb1081d47d -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0031](../../../rfcs/4-implemented/rfc-0031-topological-typechecker.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle">
<summary>Tested by (10)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoidHlwZWNoZWNrX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoibWFpbi5tdGwiLCJzb3VyY2UiOiJpbXBvcnQgaGVscGVyOjphbnN3ZXIgYXMgY29tcHV0ZTtcbmZ1biBtYWluKCkgLT4gaTY0IHsgcmV0dXJuIGFuc3dlcigpOyB9XG4ifSx7Im5hbWUiOiJoZWxwZXIubXRsIiwic291cmNlIjoicHViIGZ1biBhbnN3ZXIoKSAtPiBpNjQgeyByZXR1cm4gNDI7IH1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvbW9kdWxlX3NlbWFudGljcy9hbGlhc19pbXBvcnRfb3JpZ2luYWxfbmFtZV9ub3RfaW5fc2NvcGUiLCJuYW1lIjoiYWxpYXNfaW1wb3J0X29yaWdpbmFsX25hbWVfbm90X2luX3Njb3BlIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Im1haW4ubXRsIiwic291cmNlIjoiaW1wb3J0IGxleGVyOjpUb2tlbiBhcyBUb2s7XG5cbmZ1biBtYWluKCkge1xuICAgIGxldCBhOiBUb2sgOj0gVG9rKHZhbHVlID0gMSk7XG4gICAgYXNzZXJ0KGEudmFsdWUgPT0gMSk7XG4gICAgbGV0IGIgOj0gVG9rKHZhbHVlID0gMik7XG4gICAgYXNzZXJ0KGIudmFsdWUgPT0gMik7XG59XG4ifSx7Im5hbWUiOiJsZXhlci5tdGwiLCJzb3VyY2UiOiJwdWIgc3RydWN0IFRva2VuIHsgcHViIHZhbHVlOiBpNjQgfVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9tb2R1bGVfc2VtYW50aWNzL2FsaWFzX2ltcG9ydF91c2FibGVfYXNfdHlwZV9hbm5vdGF0aW9uX2FuZF9jb25zdHJ1Y3RvciIsIm5hbWUiOiJhbGlhc19pbXBvcnRfdXNhYmxlX2FzX3R5cGVfYW5ub3RhdGlvbl9hbmRfY29uc3RydWN0b3IifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Im1haW4ubXRsIiwic291cmNlIjoiLy8gbWV0ZWwtY29yZSMxNTg4OiBhIHZhcmlhbnQgb2YgYW4gYWxpYXNlZCBjb3JlIGVudW0gaXMgYnVpbHQgYWdhaW5zdCB0aGUgYW5ub3RhdGlvbiB0aGF0IHNwZWxsc1xuLy8gdGhlIHNhbWUgZW51bSB0aHJvdWdoIHRoZSBhbGlhcywgc28gdGhlIHR5cGUgcGFyYW1ldGVyIHRoZSB2YXJpYW50IGRvZXMgbm90IGZpeCAoYEVgKSBjb21lcyBmcm9tIGl0LlxuaW1wb3J0IHN0ZDo6Y29yZTo6UmVzdWx0IGFzIENSO1xuXG5mdW4gbWFpbigpIHtcbiAgICBsZXQgb2s6IENSPGk2NCwgU3RyaW5nPiA6PSBDUjo6T2sodmFsdWUgPSAxKTtcbiAgICBsZXQgYmFkOiBDUjxpNjQsIFN0cmluZz4gOj0gQ1I6OkVycihlcnJvciA9IFwiZVwiKTtcbiAgICBsZXQgYSA6PSBtYXRjaCAob2spIHtcbiAgICAgICAgT2sgeyB2YWx1ZSB9ID0+IHsgdmFsdWUgfSxcbiAgICAgICAgRXJyIHsgZXJyb3IgfSA9PiB7IDAgfSxcbiAgICB9O1xuICAgIGxldCBiIDo9IG1hdGNoIChiYWQpIHtcbiAgICAgICAgT2sgeyB2YWx1ZSB9ID0+IHsgXCJub25lXCIgfSxcbiAgICAgICAgRXJyIHsgZXJyb3IgfSA9PiB7IGVycm9yIH0sXG4gICAgfTtcbiAgICBhc3NlcnQoYSA9PSAxKTtcbiAgICBhc3NlcnQoYiA9PSBcImVcIik7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL21vZHVsZV9zZW1hbnRpY3MvYWxpYXNlZF9jb3JlX2VudW1fY29uc3RydWN0c192YXJpYW50c191bmRlcl9pdHNfYW5ub3RhdGlvbiIsIm5hbWUiOiJhbGlhc2VkX2NvcmVfZW51bV9jb25zdHJ1Y3RzX3ZhcmlhbnRzX3VuZGVyX2l0c19hbm5vdGF0aW9uIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Im1haW4ubXRsIiwic291cmNlIjoiaW1wb3J0IGZhY2FkZTo6RW1wdHlQYWNrZXQgYXMgRW52ZWxvcGU7XG5pbXBvcnQgZmFjYWRlOjpOdW1lcmljQm94IGFzIENvbnRhaW5lcjtcbmltcG9ydCBtb2RlbDo6e21ha2VfcGFja2V0LCBtYWtlX2JveH07XG5cbnN0cnVjdCBQYWNrZXQgeyBwdWIgaWQ6IFN0cmluZyB9XG5zdHJ1Y3QgQm94IHsgcHViIHZhbHVlOiBTdHJpbmcgfVxuZnVuIGluc3BlY3RfcGFja2V0KHBhY2tldDogRW52ZWxvcGUpIC0+IGk2NCB7IHBhY2tldC5pZCB9XG5mdW4gaW5zcGVjdF9ib3godmFsdWU6IENvbnRhaW5lcikgLT4gaTY0IHsgdmFsdWUudmFsdWUgfVxuXG5mdW4gbWFpbigpIHtcbiAgICBhc3NlcnQoaW5zcGVjdF9wYWNrZXQobWFrZV9wYWNrZXQoKSkgPT0gNyk7XG4gICAgYXNzZXJ0KGluc3BlY3RfYm94KG1ha2VfYm94KCkpID09IDkpO1xuICAgIGFzc2VydChQYWNrZXQoaWQgPSBcImxvY2FsXCIpLmlkID09IFwibG9jYWxcIik7XG4gICAgYXNzZXJ0KEJveCh2YWx1ZSA9IFwibG9jYWxcIikudmFsdWUgPT0gXCJsb2NhbFwiKTtcbn1cbiJ9LHsibmFtZSI6ImZhY2FkZS5tdGwiLCJzb3VyY2UiOiJleHBvcnQgbW9kZWw6OntFbXB0eVBhY2tldCwgTnVtZXJpY0JveH07XG4ifSx7Im5hbWUiOiJtb2RlbC5tdGwiLCJzb3VyY2UiOiJwdWIgc3RydWN0IFBhY2tldDxSPiB7IHB1YiBpZDogaTY0LCBwdWIgZGF0YTogLnsgLi5SIH0gfVxucHViIHR5cGUgRW1wdHlQYWNrZXQgOj0gUGFja2V0PC57fT47XG5wdWIgc3RydWN0IEJveDxUPiB7IHB1YiB2YWx1ZTogVCB9XG5wdWIgdHlwZSBOdW1lcmljQm94IDo9IEJveDxpNjQ+O1xucHViIGZ1biBtYWtlX3BhY2tldCgpIC0+IEVtcHR5UGFja2V0IHsgUGFja2V0KGlkID0gNywgZGF0YSA9IC57fSkgfVxucHViIGZ1biBtYWtlX2JveCgpIC0+IE51bWVyaWNCb3ggeyBCb3godmFsdWUgPSA5KSB9XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL21vZHVsZV9zZW1hbnRpY3MvaW1wb3J0ZWRfbm9taW5hbF9hbGlhc19kZWZpbml0aW9uX3Njb3BlIiwibmFtZSI6ImltcG9ydGVkX25vbWluYWxfYWxpYXNfZGVmaW5pdGlvbl9zY29wZSJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Im1haW4ubXRsIiwic291cmNlIjoiaW1wb3J0IGhlbHBlcjo6bWFrZV9tZXNzYWdlO1xuaW1wb3J0IGhlbHBlcjo6TWVzc2FnZUNhbGxiYWNrO1xuXG5mdW4gbWFpbigpIHtcbiAgICBsZXQgY2FsbGJhY2s6IE1lc3NhZ2VDYWxsYmFjayA6PSBtYWtlX21lc3NhZ2UoXCJmcm9tIGhlbHBlclwiKTtcbiAgICBhc3NlcnQoY2FsbGJhY2soKSA9PSBcImZyb20gaGVscGVyXCIpO1xufVxuIn0seyJuYW1lIjoiaGVscGVyLm10bCIsInNvdXJjZSI6InB1YiB0eXBlIE1lc3NhZ2VDYWxsYmFjayA6PSBvbmNlIGZ1bigpOiBTdHJpbmc7XG5cbnB1YiBmdW4gbWFrZV9tZXNzYWdlKG1lc3NhZ2U6IFN0cmluZykgLT4gTWVzc2FnZUNhbGxiYWNrIHtcbiAgICBbbWVzc2FnZV0gb25jZSB8fCB7IG1lc3NhZ2UgfVxufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9tb2R1bGVfc2VtYW50aWNzL3JlbGVhc2VfbWF0cml4X2Nsb3N1cmVfY3Jvc3NfbW9kdWxlIiwibmFtZSI6InJlbGVhc2VfbWF0cml4X2Nsb3N1cmVfY3Jvc3NfbW9kdWxlIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Im1haW4ubXRsIiwic291cmNlIjoiaW1wb3J0IGxpYjo6e0V2ZW50LCBldmVudHMsIHdlaWdodCwgRG9jLCBtYWtlLCBmaXJzdF9nZW5lcmljfTtcbmZ1biBtYWluKCkge1xuICAgIHZhciB0b3RhbCA6PSAwO1xuICAgIGZvciAoZSBpbiBldmVudHMoKSkgeyB0b3RhbCA9IHRvdGFsICsgd2VpZ2h0KGUpOyB9XG4gICAgYXNzZXJ0KHRvdGFsID09IDEwKTtcbiAgICBsZXQgZCA6PSBtYWtlKCk7XG4gICAgbGV0IHRpdGxlIDo9IGQudGl0bGU7XG4gICAgbGV0IHBhZ2VzIDo9IGQucGFnZXM7XG4gICAgYXNzZXJ0KHRpdGxlID09IFwidFwiKTtcbiAgICBhc3NlcnQoZmlyc3RfZ2VuZXJpYyhwYWdlcykgPT0gMyk7XG59XG4ifSx7Im5hbWUiOiJsaWIubXRsIiwic291cmNlIjoicHViIGVudW0gRXZlbnQgeyBDbGljayB7IHg6IGk2NCwgeTogaTY0IH0sIEtleSB7IGNvZGU6IGk2NCB9IH1cbnB1YiBmdW4gZXZlbnRzKCkgLT4gW0V2ZW50OyAyXSB7IFtFdmVudDo6Q2xpY2soeCA9IDEsIHkgPSAyKSwgRXZlbnQ6OktleShjb2RlID0gNyldIH1cbnB1YiBmdW4gd2VpZ2h0KGU6IEV2ZW50KSAtPiBpNjQge1xuICAgIG1hdGNoIChlKSB7IEV2ZW50OjpDbGljayB7IHgsIHkgfSA9PiB4ICsgeSwgRXZlbnQ6OktleSB7IGNvZGUgfSA9PiBjb2RlIH1cbn1cbnB1YiBzdHJ1Y3QgRG9jIHsgcHViIHRpdGxlOiBTdHJpbmcsIHB1YiBwYWdlczogW2k2NDsgMl0gfVxucHViIGZ1biBtYWtlKCkgLT4gRG9jIHsgRG9jKHRpdGxlID0gXCJ0XCIudG9fc3RyaW5nKCksIHBhZ2VzID0gWzMsIDRdKSB9XG5wdWIgZnVuIGZpcnN0X2dlbmVyaWM8VDogQ29weT4oeHM6IFtUOyAyXSkgLT4gVCB7IHhzWzBdIH1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvbW9kdWxlX3NlbWFudGljcy9yZWxlYXNlX21hdHJpeF9lbnVtX2FycmF5X2dlbmVyaWNfYWNyb3NzX21vZHVsZXMiLCJuYW1lIjoicmVsZWFzZV9tYXRyaXhfZW51bV9hcnJheV9nZW5lcmljX2Fjcm9zc19tb2R1bGVzIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDA5IiwiY29sIjpudWxsLCJjb250YWlucyI6ImNhbm5vdCBwYXR0ZXJuLW1hdGNoIG9uIHByaXZhdGUgZmllbGQgYHhgIiwibGluZSI6IjUiLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJtYWluLm10bCIsInNvdXJjZSI6ImltcG9ydCBsaWI6OntFdmVudCwgZXZlbnRzfTtcbmZ1biBtYWluKCkge1xuICAgIGZvciAoZSBpbiBldmVudHMoKSkge1xuICAgICAgICBtYXRjaCAoZSkge1xuICAgICAgICAgICAgRXZlbnQ6OkNsaWNrIHsgeCwgeSB9ID0+IGFzc2VydCh4ID09IDEpLCAvLyBFUlJPUltUMDAwOV1cbiAgICAgICAgICAgIEV2ZW50OjpLZXkgeyBjb2RlIH0gPT4gYXNzZXJ0KGNvZGUgPT0gNyksXG4gICAgICAgIH1cbiAgICB9XG59XG4ifSx7Im5hbWUiOiJsaWIubXRsIiwic291cmNlIjoicHViIGVudW0gRXZlbnQgeyBDbGljayB7IHg6IGk2NCwgeTogaTY0IH0sIEtleSB7IGNvZGU6IGk2NCB9IH1cbnB1YiBmdW4gZXZlbnRzKCkgLT4gW0V2ZW50OyAyXSB7IFtFdmVudDo6Q2xpY2soeCA9IDEsIHkgPSAyKSwgRXZlbnQ6OktleShjb2RlID0gNyldIH1cbnB1YiBmdW4gd2VpZ2h0KGU6IEV2ZW50KSAtPiBpNjQge1xuICAgIG1hdGNoIChlKSB7IEV2ZW50OjpDbGljayB7IHgsIHkgfSA9PiB4ICsgeSwgRXZlbnQ6OktleSB7IGNvZGUgfSA9PiBjb2RlIH1cbn1cbnB1YiBzdHJ1Y3QgRG9jIHsgcHViIHRpdGxlOiBTdHJpbmcsIHB1YiBwYWdlczogW2k2NDsgMl0gfVxucHViIGZ1biBtYWtlKCkgLT4gRG9jIHsgRG9jKHRpdGxlID0gXCJ0XCIudG9fc3RyaW5nKCksIHBhZ2VzID0gWzMsIDRdKSB9XG5wdWIgZnVuIGZpcnN0X2dlbmVyaWM8VDogQ29weT4oeHM6IFtUOyAyXSkgLT4gVCB7IHhzWzBdIH1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvbW9kdWxlX3NlbWFudGljcy9yZWxlYXNlX21hdHJpeF9lbnVtX3ZhcmlhbnRfZmllbGRzX3ByaXZhdGVfYWNyb3NzX21vZHVsZXMiLCJuYW1lIjoicmVsZWFzZV9tYXRyaXhfZW51bV92YXJpYW50X2ZpZWxkc19wcml2YXRlX2Fjcm9zc19tb2R1bGVzIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Im1haW4ubXRsIiwic291cmNlIjoiaW1wb3J0IG1vZGVsOjpQYWNrZXQ7XG5pbXBvcnQgc3RkOjpjb3JlOjpDbG9uZTtcblxuZnVuIG1haW4oKSB7XG4gICAgbGV0IG9yaWdpbmFsIDo9IFBhY2tldChpZCA9IDcsIG5hbWUgPSBcImNyb3NzIG1vZHVsZVwiKTtcbiAgICBsZXQgY29waWVkIDo9IG9yaWdpbmFsLmNsb25lKCk7XG4gICAgYXNzZXJ0KGNvcGllZC5pZCA9PSA3KTtcbiAgICBhc3NlcnQoY29waWVkLm5hbWUgPT0gXCJjcm9zcyBtb2R1bGVcIik7XG59XG4ifSx7Im5hbWUiOiJtb2RlbC5tdGwiLCJzb3VyY2UiOiJwdWIgc3RydWN0IFBhY2tldCBkZXJpdmVzIENsb25lIHsgcHViIGlkOiBpNjQsIHB1YiBuYW1lOiBTdHJpbmcgfVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9tb2R1bGVfc2VtYW50aWNzL3JlbGVhc2VfbWF0cml4X3JlY29yZF9jbG9uZV9jcm9zc19tb2R1bGUiLCJuYW1lIjoicmVsZWFzZV9tYXRyaXhfcmVjb3JkX2Nsb25lX2Nyb3NzX21vZHVsZSJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Im1haW4ubXRsIiwic291cmNlIjoiaW1wb3J0IHNoYXBlczo6e0ZyYW1lLCBXZWlnaCwgc3RyaXBfbGFiZWwsIHRvdGFsLCBlbXB0eV9hZnRlcn07XG5mdW4gbWFpbigpIHtcbiAgICBsZXQgZiA6PSBGcmFtZShwdWJsaWNfcm93cyA9IFsxLCAyLCAzXSwgbGFiZWwgPSBcInhcIik7XG4gICAgbGV0IHN0cmlwcGVkIDo9IHN0cmlwX2xhYmVsKGYpO1xuICAgIGFzc2VydChzdHJpcHBlZC5wdWJsaWNfcm93c1syXSA9PSAzKTtcbiAgICBhc3NlcnQodG90YWwoc3RyaXBwZWQpID09IDYpO1xuICAgIGFzc2VydCh0b3RhbCgueyAucHVibGljX3Jvd3MgPSBbNCwgNSwgNl0sIC5leHRyYSA9IHRydWUgfSkgPT0gMTUpO1xuICAgIGxldCBlIDo9IGVtcHR5X2FmdGVyKC57IC5sYWJlbCA9IFwiZ29uZVwiLnRvX3N0cmluZygpIH0pO1xuICAgIGFzc2VydChlLndlaWdoKCkgPT0gMSk7XG4gICAgYXNzZXJ0KHN0cmlwcGVkLndlaWdoKCkgPT0gMSk7XG59XG4ifSx7Im5hbWUiOiJzaGFwZXMubXRsIiwic291cmNlIjoicHViIHN0cnVjdCBGcmFtZSB7IHB1YiBwdWJsaWNfcm93czogW2k2NDsgM10sIHB1YiBsYWJlbDogU3RyaW5nIH1cbnB1YiBhc3BlY3QgV2VpZ2ggeyBmdW4gd2VpZ2goJnNlbGYpIC0+IGk2NDsgfVxuZXh0ZW5kPC4uUj4gLnsgUiB9OiBXZWlnaCB3aGVyZSBSOiBDb3B5IHsgZnVuIHdlaWdoKCZzZWxmKSAtPiBpNjQgeyAxIH0gfVxucHViIGZ1biBzdHJpcF9sYWJlbChmOiBGcmFtZSkgLT4gLnsgLnB1YmxpY19yb3dzOiBbaTY0OyAzXSB9IHtcbiAgICBsZXQgLnsgLmxhYmVsOiBfLCAuLnJlc3QgfSA6PSBmO1xuICAgIC57IC4ucmVzdCB9XG59XG5wdWIgZnVuIHRvdGFsPC4uUj4odjogLnsgLnB1YmxpY19yb3dzOiBbaTY0OyAzXSwgUiB9KSAtPiBpNjQgd2hlcmUgUjogQ29weSB7XG4gICAgdi5wdWJsaWNfcm93c1swXSArIHYucHVibGljX3Jvd3NbMV0gKyB2LnB1YmxpY19yb3dzWzJdXG59XG5wdWIgZnVuIGVtcHR5X2FmdGVyPC4uUiwgLi5SZXN0Pih2OiAueyBSIH0pIC0+IC57IFJlc3QgfSB3aGVyZSBSID0gLnsgLmxhYmVsOiBTdHJpbmcsIFJlc3QgfSB7XG4gICAgbGV0IC57IC5sYWJlbDogXywgLi5yZXN0IH0gOj0gdjtcbiAgICByZXN0XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL21vZHVsZV9zZW1hbnRpY3MvcmVsZWFzZV9tYXRyaXhfcmVjb3JkX3Jvd3NfYWNyb3NzX21vZHVsZXMiLCJuYW1lIjoicmVsZWFzZV9tYXRyaXhfcmVjb3JkX3Jvd3NfYWNyb3NzX21vZHVsZXMifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Im1haW4ubXRsIiwic291cmNlIjoiLy8gbWV0ZWwtY29yZSMxMjIzOiBhIGBkeW5gIHR5cGUgd3JpdHRlbiB3aXRoIGFuIGFzcGVjdCBpbXBvcnRlZCBgYXMgQWxpYXNgIG5hbWVzIHRoZSBkZWNsYXJlZCBhc3BlY3QsIHNvXG4vLyBpdHMgbWV0aG9kcyBhcmUgZm91bmQuXG5pbXBvcnQgcm9vdDo6c2hhcGVzOjpTaGFwZSBhcyBTaDtcbmltcG9ydCByb290OjpzaGFwZXM6OlNxO1xuZnVuIHRvdGFsKHg6ICZkeW4gU2gpIC0+IGk2NCB7IHguYXJlYSgpIH1cbmZ1biBtYWluKCkge1xuICAgIGxldCBzIDo9IFNxKHMgPSAzKTtcbiAgICBsZXQgZDogJmR5biBTaCA6PSAmcztcbiAgICBhc3NlcnQodG90YWwoJnMpID09IDkpO1xuICAgIGFzc2VydChkLmFyZWEoKSA9PSA5KTtcbn1cbiJ9LHsibmFtZSI6InNoYXBlcy5tdGwiLCJzb3VyY2UiOiJwdWIgYXNwZWN0IFNoYXBlIHsgZnVuIGFyZWEoJnNlbGYpIC0+IGk2NDsgfVxucHViIHN0cnVjdCBTcSB7IHB1YiBzOiBpNjQgfVxuZXh0ZW5kIFNxOiBTaGFwZSB7IGZ1biBhcmVhKCZzZWxmKSAtPiBpNjQgeyBzZWxmLnMgKiBzZWxmLnMgfSB9XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL21vZHVsZV9zZW1hbnRpY3MvdjBfMTVfMF9keW5fYXNwZWN0X3Rocm91Z2hfYW5faW1wb3J0X2FsaWFzIiwibmFtZSI6InYwXzE1XzBfZHluX2FzcGVjdF90aHJvdWdoX2FuX2ltcG9ydF9hbGlhcyJ9"></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.modules.imports.legality-3}

A qualified use resolves through an imported binding; an unresolved qualified path is a
name-resolution error and is not retried as an arbitrary bare name.

<!-- rfc.py:last_reviewed 8156f9b70d40f62450255e0a8c9ce9c1af2d21b4 text=5b6d761cfb92 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0031](../../../rfcs/4-implemented/rfc-0031-topological-typechecker.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Im1haW4ubXRsIiwic291cmNlIjoiaW1wb3J0IGhlbHBlcjo6KjtcbmZ1biBtYWluKCkgLT4gaTY0IHsgcmV0dXJuIGhlbHBlcjo6YW5zd2VyKCk7IH1cbiJ9LHsibmFtZSI6ImhlbHBlci5tdGwiLCJzb3VyY2UiOiJwdWIgZnVuIGFuc3dlcigpIC0+IGk2NCB7IHJldHVybiA5OTsgfVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9tb2R1bGVfc2VtYW50aWNzL3F1YWxpZmllZF9jYWxsX25vcm1hbGl6ZWRfdG9fYmFyZV9uYW1lIiwibmFtZSI6InF1YWxpZmllZF9jYWxsX25vcm1hbGl6ZWRfdG9fYmFyZV9uYW1lIn0="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.modules.imports.legality-4}

An import loads its referenced module and introduces the selected public names or module
handle into the importing module's scope.

<!-- rfc.py:last_reviewed 8156f9b70d40f62450255e0a8c9ce9c1af2d21b4 text=e95570ac4927 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0030](../../../rfcs/4-implemented/rfc-0030-module-system-redesign.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Im1haW4ubXRsIiwic291cmNlIjoiaW1wb3J0IGhlbHBlcjo6YW5zd2VyO1xuZnVuIG1haW4oKSAtPiBpNjQgeyByZXR1cm4gYW5zd2VyKCk7IH1cbiJ9LHsibmFtZSI6ImhlbHBlci5tdGwiLCJzb3VyY2UiOiJwdWIgZnVuIGFuc3dlcigpIC0+IGk2NCB7IHJldHVybiA3OyB9XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL21vZHVsZV9zZW1hbnRpY3MvZXhwbGljaXRfbmFtZWRfaW1wb3J0X2Z1bmN0aW9uX2NhbGwiLCJuYW1lIjoiZXhwbGljaXRfbmFtZWRfaW1wb3J0X2Z1bmN0aW9uX2NhbGwifQ=="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.modules.imports.legality-5}

`import m::name` binds `name` to whichever single declaration `m` provides under it — a
type, a value or an attribute, never two, since a module's declarations share one
namespace (an attribute is found only after `@`,
[attribute names](../attributes/index.md#spec.attributes.attribute-names.legality-1)) ([legality-1](#spec.modules.unified-type-and-value-namespace.legality-1)) —
whether `m` declares it or re-exports it; `export m::name` re-exports it the same way,
and an alias renames it. A module handle (`import m`) binds in a separate namespace from
both.

<!-- rfc.py:last_reviewed 3d9013f1b03e7f71531bb48fbc486ac02e52b015 text=f8a249a1966f -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Im1haW4ubXRsIiwic291cmNlIjoiaW1wb3J0IGxpYjo6UG9pbnQ7XG5cbmZ1biBtYWluKCkge1xuICAgIGxldCBwIDo9IFBvaW50KHggPSAxKTtcbiAgICBhc3NlcnQocC54ID09IDEpO1xufVxuIn0seyJuYW1lIjoibGliLm10bCIsInNvdXJjZSI6InB1YiBzdHJ1Y3QgUG9pbnQge1xuICAgIHB1YiB4OiBpNjQsXG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL21vZHVsZV9zZW1hbnRpY3MvZXhwbGljaXRfbmFtZWRfaW1wb3J0X29mX2FfdHlwZSIsIm5hbWUiOiJleHBsaWNpdF9uYW1lZF9pbXBvcnRfb2ZfYV90eXBlIn0="></details>
<!-- rfc.py:fixtures:end -->

</details>

## Re-exports

`export` [re-exports names from submodules into the current module's public API](#spec.modules.re-exports.legality-2):

<!-- doc-example: skip reason="syntax illustration only -- ast/lexer/ParseError aren't real files here" -->
```metel
// parser.mtl — facade module for the parser namespace
export ast::Ast;
export lexer::{Token, Span};
export ast::ParseError as Error;

fun main() -> i64 {
    return 0;
}
```

`export` and `import` share the same path and tree syntax. Re-exported names are indistinguishable from names defined directly in the re-exporting module.

[A re-export of a re-export resolves to the declaration at the end of the
chain](#spec.modules.re-exports.legality-3), so a name has one identity however many modules forward
it. Explicit and glob re-exports are resolved together, against the export sets of every module at
once, so an explicit `export root::b::F` finds an `F` that `b` gets from a glob. A chain that loops
without reaching a declaration (`a: export root::b::F;` beside `b: export root::a::F;`) is `T0063`. [A glob re-export forwards the public names of its source that the module
does not declare or export itself](#spec.modules.re-exports.legality-4); when glob re-exports form a
cycle, each module exports the smallest set consistent with them all.

So `a: export root::b::*;` beside `b: export root::a::*;` [exports what `a` and `b` declare and
nothing more](#spec.modules.re-exports.legality-4). If `a` declares a
private `F` and `b` a public one, `a` does not export `F` and `import a::F` is `T0009`, while a module
that glob-re-exports both exports `b::F`.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.modules.re-exports.legality-1}

A re-export may expose only a declaration that is public in its source module. Re-exporting
a private source declaration is a `T0009` visibility error.

<!-- rfc.py:last_reviewed cfff5473333ed9035b5f8fc9ecf285c8fc394a1d text=8da79f1b30b5 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0031](../../../rfcs/4-implemented/rfc-0031-topological-typechecker.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDA5IiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoidHlwZWNoZWNrX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoibWFpbi5tdGwiLCJzb3VyY2UiOiJpbXBvcnQgZmFjYWRlOjpzZWNyZXQ7XG5mdW4gbWFpbigpIC0+IGk2NCB7IHNlY3JldCgpIH1cbiJ9LHsibmFtZSI6ImZhY2FkZS5tdGwiLCJzb3VyY2UiOiJleHBvcnQgaGVscGVyOjpzZWNyZXQ7XG4ifSx7Im5hbWUiOiJoZWxwZXIubXRsIiwic291cmNlIjoiZnVuIHNlY3JldCgpIC0+IGk2NCB7IDQyIH1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvbW9kdWxlX3NlbWFudGljcy9yZmMwMDMxX3JlZXhwb3J0X3ByaXZhdGVfaXRlbV9pc190MDAwOSIsIm5hbWUiOiJyZmMwMDMxX3JlZXhwb3J0X3ByaXZhdGVfaXRlbV9pc190MDAwOSJ9"></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.modules.re-exports.legality-2}

A re-export makes a public source declaration available through the current module's
public API, including under an alias; importers may use it as a declaration of the facade.

<!-- rfc.py:last_reviewed 8156f9b70d40f62450255e0a8c9ce9c1af2d21b4 text=9599e3ba6be0 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0030](../../../rfcs/4-implemented/rfc-0030-module-system-redesign.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Im1haW4ubXRsIiwic291cmNlIjoiaW1wb3J0IGZhY2FkZTo6YW5zd2VyO1xuZnVuIG1haW4oKSAtPiBpNjQgeyByZXR1cm4gYW5zd2VyKCk7IH1cbiJ9LHsibmFtZSI6ImZhY2FkZS5tdGwiLCJzb3VyY2UiOiJpbXBvcnQgaGVscGVyOjphbnN3ZXI7XG5leHBvcnQgaGVscGVyOjphbnN3ZXI7XG4ifSx7Im5hbWUiOiJoZWxwZXIubXRsIiwic291cmNlIjoicHViIGZ1biBhbnN3ZXIoKSAtPiBpNjQgeyByZXR1cm4gNDI7IH1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvbW9kdWxlX3NlbWFudGljcy9mYWNhZGVfcmVfZXhwb3J0c19pdGVtX2FuZF9jb25zdW1lcl9jYW5fdXNlX2l0IiwibmFtZSI6ImZhY2FkZV9yZV9leHBvcnRzX2l0ZW1fYW5kX2NvbnN1bWVyX2Nhbl91c2VfaXQifQ=="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.modules.re-exports.legality-3}

> **Pending** metel-core#2567 the current interpreter rejects the import cycle such a chain needs.

A re-export whose path names another re-export resolves through the chain to the declaration it
reaches; every use, visibility check and dependency goes to that declaration, and visibility is checked
at each step of the chain. Explicit re-exports are resolved against the same smallest export sets as
glob re-exports ([legality-4](#spec.modules.re-exports.legality-4)): an explicit `export m::F` exports
`F` with the declaration `m`'s export set gives `F`. If explicit re-exports form a loop that no
declaration reaches, the program is rejected with `T0063` at the re-export of the loop that comes first
in program order, module path first and then position, naming the loop from it. Otherwise an explicit `export m::F` looks `F` up in `m`'s declarations and export set
together: a private declaration of `m` found there is `T0009`
([legality-1](#spec.modules.re-exports.legality-1)), and no `F` at all is `T0003`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2567" reason="Re-export chains across a cycle need cyclic imports, which the current interpreter rejects." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2567: Re-export chains across a cycle need cyclic imports, which the current interpreter rejects._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.modules.re-exports.legality-4}

> **Pending** metel-core#2567 the current interpreter rejects the import cycle mutual glob re-exports need.

The names `export m::*` contributes are the pairs of a name and a declaration in `m`'s export set that
the module's own declarations and explicit exports do not shadow, shadowing by name before visibility.
Only public declarations are in an export set. Across glob re-exports that form a cycle, each module's
export set is the smallest one satisfying these rules. One declaration reached by two routes is one
candidate; two different declarations under one name conflict, with `T0011` where the name is used.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2567" reason="Mutual glob re-exports need cyclic imports, which the current interpreter rejects." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2567: Mutual glob re-exports need cyclic imports, which the current interpreter rejects._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

`pub` and `export` serve different roles:

| Keyword | Purpose |
|---|---|
| `pub` | Marks a declaration in this file as externally accessible |
| `export path::Name;` | Re-exports a name from a submodule into this module's public API |

A bare `export path::Name;` also loads `path`'s module file, exactly as an `import` of the same path would — otherwise a name reachable *only* through a re-export, with no `import` anywhere pulling its module in directly, would never actually resolve: it would exist nowhere in the compiled program for the re-export to point at. `export` and `import` therefore build the module graph together; an `export` is not merely a post-load renaming step over files `import` already loaded.

## Import Conflicts

Two explicit imports that bind the same local name in the same module are [a compile-time error at the second import](#spec.modules.import-conflicts.legality-1).

Glob imports sit below explicit imports in the [resolution order](name-resolution.md#name-resolution-order):

| Tier | Source |
|------|--------|
| User globs | Explicit `import path::*` in source |
| Prelude | `std::prelude`, in every module |

Conflict rules:
- Local declarations beat all glob imports.
- Explicit imports beat all glob imports.
- A `User` glob silently wins over a `Std` glob for the same name (no error).
- Two `User` globs exporting the same name are [a conflict error (T0011) only if that name is actually referenced](#spec.modules.import-conflicts.legality-2).

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.modules.import-conflicts.legality-1}

Two explicit imports that bind the same local name are rejected with `T0011` at import
time.

<!-- rfc.py:last_reviewed 8156f9b70d40f62450255e0a8c9ce9c1af2d21b4 text=13763ad09c54 -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDExIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoidHlwZWNoZWNrX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoibWFpbi5tdGwiLCJzb3VyY2UiOiJpbXBvcnQgYTo6Zm9vO1xuaW1wb3J0IGI6OmZvbztcbmZ1biBtYWluKCkgLT4gaTY0IHsgcmV0dXJuIGZvbygpOyB9XG4ifSx7Im5hbWUiOiJhLm10bCIsInNvdXJjZSI6InB1YiBmdW4gZm9vKCkgLT4gaTY0IHsgcmV0dXJuIDE7IH1cbiJ9LHsibmFtZSI6ImIubXRsIiwic291cmNlIjoicHViIGZ1biBmb28oKSAtPiBpNjQgeyByZXR1cm4gMjsgfVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9tb2R1bGVfc2VtYW50aWNzL3R3b19leHBsaWNpdF9pbXBvcnRzX3NhbWVfbG9jYWxfbmFtZV9pc190MDAxMSIsIm5hbWUiOiJ0d29fZXhwbGljaXRfaW1wb3J0c19zYW1lX2xvY2FsX25hbWVfaXNfdDAwMTEifQ=="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.modules.import-conflicts.legality-2}

A collision between two user glob imports is rejected with `T0011` only when code refers
to the ambiguous name.

<!-- rfc.py:last_reviewed 8156f9b70d40f62450255e0a8c9ce9c1af2d21b4 text=aca4eba2bce9 -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDExIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoidHlwZWNoZWNrX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoibWFpbi5tdGwiLCJzb3VyY2UiOiJpbXBvcnQgYTo6KjtcbmltcG9ydCBiOjoqO1xuZnVuIG1haW4oKSAtPiBpNjQgeyByZXR1cm4gZm9vKCk7IH1cbiJ9LHsibmFtZSI6ImEubXRsIiwic291cmNlIjoicHViIGZ1biBmb28oKSAtPiBpNjQgeyByZXR1cm4gMTsgfVxuIn0seyJuYW1lIjoiYi5tdGwiLCJzb3VyY2UiOiJwdWIgZnVuIGZvbygpIC0+IGk2NCB7IHJldHVybiAyOyB9XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL21vZHVsZV9zZW1hbnRpY3MvdHdvX2dsb2JfaW1wb3J0c19zYW1lX25hbWVfaXNfdDAwMTEiLCJuYW1lIjoidHdvX2dsb2JfaW1wb3J0c19zYW1lX25hbWVfaXNfdDAwMTEifQ=="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.modules.import-conflicts.legality-3}

An explicit import takes precedence over a glob-imported binding of the same name.

<!-- rfc.py:last_reviewed 8156f9b70d40f62450255e0a8c9ce9c1af2d21b4 text=53c7b0638a49 -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Im1haW4ubXRsIiwic291cmNlIjoiaW1wb3J0IGE6OmZvbztcbmltcG9ydCBiOjoqO1xuZnVuIG1haW4oKSAtPiBpNjQgeyByZXR1cm4gZm9vKCk7IH1cbiJ9LHsibmFtZSI6ImEubXRsIiwic291cmNlIjoicHViIGZ1biBmb28oKSAtPiBpNjQgeyByZXR1cm4gMTsgfVxuIn0seyJuYW1lIjoiYi5tdGwiLCJzb3VyY2UiOiJwdWIgZnVuIGZvbygpIC0+IGk2NCB7IHJldHVybiAyOyB9XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL21vZHVsZV9zZW1hbnRpY3MvZXhwbGljaXRfaW1wb3J0X3dpbnNfb3Zlcl9nbG9iX3NhbWVfbmFtZSIsIm5hbWUiOiJleHBsaWNpdF9pbXBvcnRfd2luc19vdmVyX2dsb2Jfc2FtZV9uYW1lIn0="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.modules.import-conflicts.legality-4}

Import conflicts follow their binding kind: duplicate explicit imports fail immediately,
ambiguous user-glob names fail when referenced, and an explicit import disambiguates a
glob-provided name.

<!-- rfc.py:last_reviewed 8156f9b70d40f62450255e0a8c9ce9c1af2d21b4 text=2630e6926fbf -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0030](../../../rfcs/4-implemented/rfc-0030-module-system-redesign.md), [rfc-0031](../../../rfcs/4-implemented/rfc-0031-topological-typechecker.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (3)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Im1haW4ubXRsIiwic291cmNlIjoiaW1wb3J0IGE6OmZvbztcbmltcG9ydCBiOjoqO1xuZnVuIG1haW4oKSAtPiBpNjQgeyByZXR1cm4gZm9vKCk7IH1cbiJ9LHsibmFtZSI6ImEubXRsIiwic291cmNlIjoicHViIGZ1biBmb28oKSAtPiBpNjQgeyByZXR1cm4gMTsgfVxuIn0seyJuYW1lIjoiYi5tdGwiLCJzb3VyY2UiOiJwdWIgZnVuIGZvbygpIC0+IGk2NCB7IHJldHVybiAyOyB9XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL21vZHVsZV9zZW1hbnRpY3MvZXhwbGljaXRfaW1wb3J0X3dpbnNfb3Zlcl9nbG9iX3NhbWVfbmFtZSIsIm5hbWUiOiJleHBsaWNpdF9pbXBvcnRfd2luc19vdmVyX2dsb2Jfc2FtZV9uYW1lIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDExIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoidHlwZWNoZWNrX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoibWFpbi5tdGwiLCJzb3VyY2UiOiJpbXBvcnQgYTo6Zm9vO1xuaW1wb3J0IGI6OmZvbztcbmZ1biBtYWluKCkgLT4gaTY0IHsgcmV0dXJuIGZvbygpOyB9XG4ifSx7Im5hbWUiOiJhLm10bCIsInNvdXJjZSI6InB1YiBmdW4gZm9vKCkgLT4gaTY0IHsgcmV0dXJuIDE7IH1cbiJ9LHsibmFtZSI6ImIubXRsIiwic291cmNlIjoicHViIGZ1biBmb28oKSAtPiBpNjQgeyByZXR1cm4gMjsgfVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9tb2R1bGVfc2VtYW50aWNzL3R3b19leHBsaWNpdF9pbXBvcnRzX3NhbWVfbG9jYWxfbmFtZV9pc190MDAxMSIsIm5hbWUiOiJ0d29fZXhwbGljaXRfaW1wb3J0c19zYW1lX2xvY2FsX25hbWVfaXNfdDAwMTEifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDExIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoidHlwZWNoZWNrX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoibWFpbi5tdGwiLCJzb3VyY2UiOiJpbXBvcnQgYTo6KjtcbmltcG9ydCBiOjoqO1xuZnVuIG1haW4oKSAtPiBpNjQgeyByZXR1cm4gZm9vKCk7IH1cbiJ9LHsibmFtZSI6ImEubXRsIiwic291cmNlIjoicHViIGZ1biBmb28oKSAtPiBpNjQgeyByZXR1cm4gMTsgfVxuIn0seyJuYW1lIjoiYi5tdGwiLCJzb3VyY2UiOiJwdWIgZnVuIGZvbygpIC0+IGk2NCB7IHJldHVybiAyOyB9XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL21vZHVsZV9zZW1hbnRpY3MvdHdvX2dsb2JfaW1wb3J0c19zYW1lX25hbWVfaXNfdDAwMTEiLCJuYW1lIjoidHdvX2dsb2JfaW1wb3J0c19zYW1lX25hbWVfaXNfdDAwMTEifQ=="></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.modules.import-conflicts.legality-5}

Two explicit imports of one local name conflict regardless of namespace category: a
module's type and value declarations now share one namespace
([legality-1](#spec.modules.unified-type-and-value-namespace.legality-1)), so a struct
`Foo` in module `a` and a function `Foo` in module `b` can no longer both be imported
under that name — `import a::Foo;` and `import b::Foo;` together are the cross-namespace
import conflict of
[unified-type-and-value-namespace legality-2](#spec.modules.unified-type-and-value-namespace.legality-2),
not a legal pairing. Two imports that both provide a *type* `Foo`, or both a *value*
`Foo`, remain the same-namespace conflict of
[legality-4](#spec.modules.import-conflicts.legality-4).

<!-- rfc.py:last_reviewed 3d9013f1b03e7f71531bb48fbc486ac02e52b015 text=ba46bf93a43d -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDExIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoidHlwZWNoZWNrX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoibWFpbi5tdGwiLCJzb3VyY2UiOiIvLyBtZXRlbC1jb3JlIzIxOTggKFJGQy0wMTAwKTogYGFgIHByb3ZpZGVzIGEgdHlwZSBgRm9vYCBhbmQgYGJgIGEgdmFsdWUgYEZvb2AuIEJvdGggaW1wb3J0c1xuLy8gYmluZCB0aGUgc2FtZSBsb2NhbCBuYW1lOyBzaW5jZSBhIHR5cGUgYW5kIGEgdmFsdWUgbWF5IG5vIGxvbmdlciBjb2V4aXN0IHVuZGVyIG9uZSBuYW1lLFxuLy8gdGhpcyBjb25mbGljdHMgZXhhY3RseSBhcyB0d28gaW1wb3J0cyBvZiB0aGUgc2FtZSBuYW1lc3BhY2UgYWxyZWFkeSBkaWQgKG1ldGVsLWNvcmUjMTU3NydzXG4vLyBwcmlvciBiZWhhdmlvciwgcmV2ZXJzZWQpLlxuaW1wb3J0IGE6OkZvbztcbmltcG9ydCBiOjpGb287XG5cbmZ1biBtYWluKCkge31cbiJ9LHsibmFtZSI6ImEubXRsIiwic291cmNlIjoicHViIHN0cnVjdCBGb28ge1xuICAgIHB1YiB4OiBpNjQsXG59XG4ifSx7Im5hbWUiOiJiLm10bCIsInNvdXJjZSI6InB1YiBmdW4gRm9vKCkgLT4gaTY0IHtcbiAgICA1XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9zdHJ1Y3RzL2ltcG9ydHNfb2Zfb25lX25hbWVfaW5fZGlmZmVyZW50X25hbWVzcGFjZXNfY29uZmxpY3QiLCJuYW1lIjoiaW1wb3J0c19vZl9vbmVfbmFtZV9pbl9kaWZmZXJlbnRfbmFtZXNwYWNlc19jb25mbGljdCJ9"></details>
<!-- rfc.py:fixtures:end -->

</details>

## Unified Type and Value Namespace

A module's nominal type declarations (`struct`, `enum`, `aspect`, type alias) and its
ordinary value declarations (`fun`, `let`/`var` at module scope) share one namespace. A
name denotes one declaration: a type, a function or a binding. Free functions are not
overloaded, so two functions of one name collide too.

Declaring a type and a value, or two types, under the same name in the same scope is
[an ordinary redeclaration error](#spec.modules.unified-type-and-value-namespace.legality-1)
— the same check that already runs within one namespace, narrowed to cover both. The
collision is per scope, not program-wide: two different modules may each declare their
own `Foo`, one a struct and one a function, exactly as two modules may each declare
their own function named `f` today.

<!-- doc-example: expect-fail reason="illustrates the redeclaration error itself, now implemented" -->
```metel
struct Ticket { value: i64 }
fun Ticket(input: i64) -> i64 { input + 100 }   // a redeclaration error
```

Imports inherit the same narrowing: an import or re-export bringing a name into a
scope where the unified namespace already has a declaration of that name — in either
category — conflicts the same way a local redeclaration does, since both go through
the same namespace-aware path.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.modules.unified-type-and-value-namespace.legality-1}

A module's `struct`, `enum`, `aspect`, and type-alias declarations share one namespace
with its `fun`, `let`, and `var` declarations at module scope. Declaring a type and a
value, or two types, or two values, under the same name in the same scope is a
redeclaration error. Two functions of one name are two values of one name. The collision is
scoped per module, not program-wide.

<!-- rfc.py:last_reviewed 8c1ea1466ae0621184adba0d01ce4dfde1ae1604 text=a6c52dfd4dad -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0100](../../../rfcs/4-implemented/rfc-0100-constructor-call-construction.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (2)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDM3IiwiY29sIjpudWxsLCJjb250YWlucyI6ImR1cGxpY2F0ZSBkZWNsYXJhdGlvbiBvZiB2YWx1ZSBgQmFyYCIsImxpbmUiOm51bGwsInN0YXR1cyI6InR5cGVjaGVja19lcnJvciJ9LCJmaWxlcyI6W3sibmFtZSI6Im5lZ19lbnVtX2FuZF9sZXRfb2Zfb25lX25hbWVfaXNfdDAwMzcubXRsIiwic291cmNlIjoiLy8gbWV0ZWwtY29yZSMyMTk4IChSRkMtMDEwMCk6IGEgdHlwZSBhbmQgYSB2YWx1ZSBtYXkgbm8gbG9uZ2VyIHNoYXJlIGEgbmFtZSwgaW4gYW55IHBhaXJpbmdcbi8vIG9mIGRlY2xhcmF0aW9uIGtpbmRzIC0tIGFuIGVudW0gYW5kIGEgYGxldGAgY29sbGlkZSBleGFjdGx5IGFzIGEgc3RydWN0IGFuZCBhIGZ1bmN0aW9uIGRvLlxuZW51bSBCYXIgeyBBIH1cbmxldCBCYXIgOj0gNztcblxuZnVuIG1haW4oKSB7fVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvdHlwZXMvbmVnX2VudW1fYW5kX2xldF9vZl9vbmVfbmFtZV9pc190MDAzNy5tdGwiLCJuYW1lIjoibmVnX2VudW1fYW5kX2xldF9vZl9vbmVfbmFtZV9pc190MDAzNy5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDM3IiwiY29sIjpudWxsLCJjb250YWlucyI6ImR1cGxpY2F0ZSBkZWNsYXJhdGlvbiBvZiB2YWx1ZSBgRm9vYCIsImxpbmUiOm51bGwsInN0YXR1cyI6InR5cGVjaGVja19lcnJvciJ9LCJmaWxlcyI6W3sibmFtZSI6Im5lZ19zdHJ1Y3RfYW5kX2Z1bmN0aW9uX29mX29uZV9uYW1lX2lzX3QwMDM3Lm10bCIsInNvdXJjZSI6Ii8vIG1ldGVsLWNvcmUjMjE5OCAoUkZDLTAxMDApOiBhIHR5cGUgYW5kIGEgdmFsdWUgbWF5IG5vIGxvbmdlciBzaGFyZSBhIG5hbWUsIHJldmVyc2luZ1xuLy8gbWV0ZWwtY29yZSMxNTYwJ3MgcHJpb3IgcG9saWN5IChwaW5uZWQgYnkgdGhpcyBmaXh0dXJlJ3Mgb3duIGZvcm1lciBjb250ZW50KS5cbnN0cnVjdCBGb28geyB4OiBpNjQgfVxuZnVuIEZvbygpIC0+IGk2NCB7IDUgfVxuXG5mdW4gbWFpbigpIHt9XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL3R5cGVjaGVja2luZy90eXBlcy9uZWdfc3RydWN0X2FuZF9mdW5jdGlvbl9vZl9vbmVfbmFtZV9pc190MDAzNy5tdGwiLCJuYW1lIjoibmVnX3N0cnVjdF9hbmRfZnVuY3Rpb25fb2Zfb25lX25hbWVfaXNfdDAwMzcubXRsIn0="></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.modules.unified-type-and-value-namespace.legality-2}

An import or re-export bringing a name into scope conflicts with an existing
declaration or import of that name in either namespace category, following the same
explicit-versus-glob precedence and glob ambiguity rules as same-namespace import
conflicts ([Import Conflicts](#import-conflicts)).

<!-- rfc.py:last_reviewed 3d9013f1b03e7f71531bb48fbc486ac02e52b015 text=0badf60962c2 -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDExIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoidHlwZWNoZWNrX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoibWFpbi5tdGwiLCJzb3VyY2UiOiIvLyBtZXRlbC1jb3JlIzIxOTggKFJGQy0wMTAwKTogYGFgIHByb3ZpZGVzIGEgdHlwZSBgRm9vYCBhbmQgYGJgIGEgdmFsdWUgYEZvb2AuIEJvdGggaW1wb3J0c1xuLy8gYmluZCB0aGUgc2FtZSBsb2NhbCBuYW1lOyBzaW5jZSBhIHR5cGUgYW5kIGEgdmFsdWUgbWF5IG5vIGxvbmdlciBjb2V4aXN0IHVuZGVyIG9uZSBuYW1lLFxuLy8gdGhpcyBjb25mbGljdHMgZXhhY3RseSBhcyB0d28gaW1wb3J0cyBvZiB0aGUgc2FtZSBuYW1lc3BhY2UgYWxyZWFkeSBkaWQgKG1ldGVsLWNvcmUjMTU3NydzXG4vLyBwcmlvciBiZWhhdmlvciwgcmV2ZXJzZWQpLlxuaW1wb3J0IGE6OkZvbztcbmltcG9ydCBiOjpGb287XG5cbmZ1biBtYWluKCkge31cbiJ9LHsibmFtZSI6ImEubXRsIiwic291cmNlIjoicHViIHN0cnVjdCBGb28ge1xuICAgIHB1YiB4OiBpNjQsXG59XG4ifSx7Im5hbWUiOiJiLm10bCIsInNvdXJjZSI6InB1YiBmdW4gRm9vKCkgLT4gaTY0IHtcbiAgICA1XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9zdHJ1Y3RzL2ltcG9ydHNfb2Zfb25lX25hbWVfaW5fZGlmZmVyZW50X25hbWVzcGFjZXNfY29uZmxpY3QiLCJuYW1lIjoiaW1wb3J0c19vZl9vbmVfbmFtZV9pbl9kaWZmZXJlbnRfbmFtZXNwYWNlc19jb25mbGljdCJ9"></details>
<!-- rfc.py:fixtures:end -->

</details>
