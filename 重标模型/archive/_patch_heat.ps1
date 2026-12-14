$path = 'D:\BaiduSyncdisk\成都理工大学重要文件夹\2025论文\2cost importance performanc analysis\重构_v01\重标模型\fig1.html'
$t = Get-Content $path -Raw -Encoding UTF8

$oldStart = $t.IndexOf('<div class="card tint-sand" style="width:440px">')
$oldEndMarker = '        <div class="caption">agreement screened before the mean weight is used</div>'
$oldEnd = $t.IndexOf($oldEndMarker, $oldStart) + $oldEndMarker.Length

if ($oldStart -lt 0 -or $oldEnd -lt $oldStart) { throw 'marker not found' }

$new = @'
<div class="card tint-sand" style="width:400px">
      <div>
        <div class="ctitle">Workload elicited by experts</div>
        <svg width="370" height="96" viewBox="0 0 370 96">
          <g font-family="Times New Roman" font-size="11" fill="#6A7681">
            <text x="28" y="10">a&#8321;</text><text x="66" y="10">a&#8322;</text><text x="104" y="10">a&#8323;</text>
            <text x="186" y="10">&#8230; a&#8342;</text>
          </g>
          <g font-family="Times New Roman" font-size="11" fill="#5A6772">
            <text x="0" y="26">R1</text><text x="0" y="46">R2</text><text x="0" y="66">R3</text>
          </g>
          <g fill="#F6E7CE" stroke="#CBA36D">
            <rect x="24" y="14" width="32" height="16"/><rect x="62" y="14" width="32" height="16"/><rect x="100" y="14" width="32" height="16"/>
            <rect x="24" y="34" width="32" height="16"/><rect x="62" y="34" width="32" height="16"/><rect x="100" y="34" width="32" height="16"/>
            <rect x="24" y="54" width="32" height="16"/><rect x="62" y="54" width="32" height="16"/><rect x="100" y="54" width="32" height="16"/>
          </g>
          <g fill="#FBF6EC" stroke="#D9C39D" stroke-dasharray="4 3">
            <rect x="146" y="14" width="168" height="16"/>
            <rect x="146" y="34" width="168" height="16"/>
            <rect x="146" y="54" width="168" height="16"/>
          </g>
          <text x="152" y="26" font-size="10.5" fill="#9A835C" font-family="Times New Roman">one cell per aspect, one row per rater</text>
          <text x="152" y="46" font-size="10.5" fill="#9A835C" font-family="Times New Roman">scale anchored 1 (light) to 5 (heavy)</text>
          <text x="152" y="66" font-size="10.5" fill="#9A835C" font-family="Times New Roman">filled in independently, then compared</text>
          <g>
            <rect x="24" y="80" width="14" height="9" fill="#FBF6EC" stroke="#CBA36D"/>
            <rect x="40" y="80" width="14" height="9" fill="#F0DFC4" stroke="#CBA36D"/>
            <rect x="56" y="80" width="14" height="9" fill="#E8C99A" stroke="#CBA36D"/>
            <rect x="72" y="80" width="14" height="9" fill="#D9A860" stroke="#CBA36D"/>
            <rect x="88" y="80" width="14" height="9" fill="#C08E3F" stroke="#CBA36D"/>
            <text x="108" y="88" font-size="10.5" fill="#8A6A38" font-family="Times New Roman">rating scale</text>
          </g>
          <text x="226" y="88" font-size="11" fill="#4E5B66" font-family="Times New Roman">raters kept anonymous</text>
        </svg>
        <div class="caption">agreement screened before the mean weight is used</div>
      </div>
    </div>
'@

$t2 = $t.Substring(0, $oldStart) + $new + $t.Substring($oldEnd)
Set-Content -LiteralPath $path -Value $t2 -Encoding UTF8 -NoNewline
'ok'
