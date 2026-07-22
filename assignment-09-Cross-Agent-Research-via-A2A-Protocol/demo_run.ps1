
$ErrorActionPreference = "Stop"

# Ensure output folder exists
if (-not (Test-Path "outputs")) {
    New-Item -ItemType Directory -Path "outputs" | Out-Null
}

# Run two demo topics against WriterAgent and save output to files.
# Ensure WriterAgent is running on http://localhost:8002.

$topics = @(
    "The impact of AI coding assistants on software engineering productivity",
    "The adoption of platform engineering in modern DevOps organizations"
)

$index = 1

foreach ($topic in $topics) {
    Write-Host "Sending topic ${index}:`n$topic`n"

    $body = @{ topic = $topic } | ConvertTo-Json

    try {
        $response = Invoke-RestMethod -Uri "http://localhost:8002/research" -Method Post -Body $body -ContentType 'application/json'

        $filename = "outputs/topic_${index}_brief.md"

        $content = "# Topic $index Brief`n`n" +
            "## Topic`n$($response.topic)`n`n" +
            "## Task ID`n$($response.task_id)`n`n" +
            "## Research Result`n$($response.research_result)`n`n" +
            "## Article`n$($response.article)`n"

        $content | Out-File -FilePath $filename -Encoding utf8
        Write-Host "Saved article to $filename`n"
    }
    catch {
        Write-Host "Failed to run topic ${index}: $($_.Exception.Message)"
    }

    $index++
}
