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
