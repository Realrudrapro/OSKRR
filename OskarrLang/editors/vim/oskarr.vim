" OskarrLang syntax for Vim and Neovim
if exists("b:current_syntax") | finish | endif
syn keyword oskarrKeyword if elif else end while for in return break continue let func and or not
syn keyword oskarrConstant true false nil pi
syn match oskarrNumber "\<\d\+\(\.\d\+\)\?\>"
syn region oskarrString start=+"+ skip=+\\.+ end=+"\|$+
syn region oskarrString start=+'+ skip=+\\.+ end=+'\|$+
syn match oskarrComment "#.*$"
syn match oskarrFunction "\<\h\w*\ze\s*("
syn match oskarrGui "\<gui\.\w\+"
hi def link oskarrKeyword Keyword
hi def link oskarrConstant Constant
hi def link oskarrNumber Number
hi def link oskarrString String
hi def link oskarrComment Comment
hi def link oskarrFunction Function
hi def link oskarrGui Special
setlocal commentstring=#\ %s
let b:current_syntax = "oskarr"
