<template>
  <div class="version-history">
    <h3>Version History</h3>
    <div v-if="!versionHistory || versionHistory.length === 0" class="empty-state">
      No exports yet.
    </div>
    <table v-else class="version-table">
      <thead>
        <tr>
          <th>Version</th>
          <th>Date</th>
          <th>Author</th>
          <th>Notes</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="entry in versionHistory" :key="entry.export_version">
          <td>v{{ entry.export_version }}</td>
          <td>{{ entry.date }}</td>
          <td>{{ entry.author }}</td>
          <td>{{ entry.notes }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
defineProps({
  versionHistory: { type: Array, default: () => [] },
})
</script>

<style scoped>
.version-history { margin-top: 24px; }
.version-history h3 {
  font-size: 14px; font-weight: 600; color: #475569; margin-bottom: 12px;
  padding-bottom: 8px; border-bottom: 1px solid #e2e8f0;
}

.version-table {
  width: 100%; border-collapse: collapse; font-size: 13px;
}
.version-table th {
  text-align: left; padding: 7px 10px;
  background: #f8fafc; font-weight: 600; color: #475569; font-size: 12px;
  border-bottom: 2px solid #e2e8f0;
}
.version-table td {
  padding: 8px 10px; border-bottom: 1px solid #f1f5f9; color: #374151; vertical-align: top;
}
.version-table tbody tr:hover { background: #f8fafc; }

.empty-state {
  padding: 24px; text-align: center; color: #94a3b8;
  border: 1px dashed #e2e8f0; border-radius: 6px; font-size: 13px;
}
</style>
